#!/usr/bin/env python3
"""
SA-TV channel checker (runs on GitHub Actions every 3 hours, or when someone reports a broken channel).

What it does for playlist/channels.m3u:
  * tests every link (HLS playlist + first segment, or a few bytes of an audio stream)
  * working links are moved first, so the app tries them first
  * if EVERY link of a channel fails, it looks for replacements in the public iptv-org lists:
      - same tvg-id (exact same channel), or
      - same channel name, but ONLY inside the list of the channel's own language (Bengali channels are
        matched only against iptv-org's Bengali list, Hindi only against the Hindi list), so
        "Colors Bangla" can never be replaced by the Hindi "Colors".
      FM Radio is never touched (iptv-org has no radio). Sports/Kids are matched by tvg-id only.
    Each candidate is TESTED, and only the ones that really play are added as the first links
    (old links are kept as backups)
  * before saving it checks the new playlist: no channel lost, every entry well-formed
  * writes playlist/STATUS.md (+ report.md) so you can see which channels still fail

It NEVER deletes a channel and never hides one: GitHub servers are in the USA, so India/Bangladesh
only streams can look "dead" from there even though they work for your users. You decide what to remove.
"""
import concurrent.futures as cf
import http.client
import ipaddress
import os
import socket
import re
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urljoin, urlparse

PLAYLIST = os.environ.get("PLAYLIST", "playlist/channels.m3u")
STATUS = os.environ.get("STATUS_FILE", "playlist/STATUS.md")
REPORT = os.environ.get("REPORT_FILE", "report.md")
INDEX_URL = os.environ.get("INDEX_URL", "https://iptv-org.github.io/iptv/index.m3u")
MAX_ADD = 2            # at most this many NEW links are added per broken channel
INDEX_FILE = os.environ.get("INDEX_FILE", "")  # only for offline tests
LANG_URL = os.environ.get("LANG_URL", "https://iptv-org.github.io/iptv/languages/{code}.m3u")
LANG_DIR = os.environ.get("LANG_DIR", "")      # only for offline tests: folder with <code>.m3u
GROUP_LANG = {"indian bengali": "ben", "bangladesh": "ben", "hindi": "hin"}
UA = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"


def _public(url):
    """False for localhost / private / link-local addresses: playlists are third-party, never let them
    make the GitHub runner call internal addresses."""
    try:
        host = urlparse(url).hostname
        if not host:
            return False
        return all(ipaddress.ip_address(sa[0]).is_global for *_, sa in socket.getaddrinfo(host, None))
    except Exception:
        return False


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _public(newurl):
            raise urllib.error.URLError("redirect to a non-public address blocked")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_opener = urllib.request.build_opener(_SafeRedirect)


def http_get(url, timeout=12, rng=None, maxbytes=65536):
    if not _public(url):
        raise OSError("non-public address blocked")
    headers = {"User-Agent": UA}
    if rng:
        headers["Range"] = rng
    req = urllib.request.Request(url, headers=headers)
    with _opener.open(req, timeout=timeout) as r:
        return r.status, r.geturl(), r.read(maxbytes)


def media_lines(text):
    return [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("#")]


def alive(url):
    try:
        path = url.lower().split("?")[0]
        if path.endswith(".m3u8") or ".m3u8" in url.lower():
            st, final, body = http_get(url)
            text = body.decode("utf-8", "ignore")
            if st != 200 or not text.lstrip().startswith("#EXTM3U"):
                return False
            lines = media_lines(text)
            if not lines:
                return False
            nxt = urljoin(final, lines[0])
            if ".m3u8" in nxt.lower():  # master playlist -> media playlist
                st2, final2, body2 = http_get(nxt)
                t2 = body2.decode("utf-8", "ignore")
                if st2 != 200 or not t2.lstrip().startswith("#EXTM3U"):
                    return False
                segs = media_lines(t2)
                if not segs:
                    return False
                seg = urljoin(final2, segs[-1])
            else:
                seg = urljoin(final, lines[-1])
            st3, _, b3 = http_get(seg, rng="bytes=0-1023", maxbytes=1024)
            return st3 in (200, 206) and len(b3) > 0
        st, _, body = http_get(url, maxbytes=2048)  # radio / direct stream
        return st == 200 and len(body) > 0
    except http.client.BadStatusLine as e:  # Shoutcast "ICY 200 OK"
        return "ICY" in str(e)
    except Exception:
        return False


def parse(path):
    """Returns (header lines, entries). Your own '# comment' / '##disabled' lines are kept."""
    header, entries, pending, comments = [], [], None, []
    for raw in open(path, encoding="utf-8").read().splitlines():
        line = raw.strip()
        if line.startswith("#EXTINF"):
            pending = raw
        elif line.startswith("#"):
            if pending is None:
                (comments if entries else header).append(raw)
        elif not line:
            if pending is None and not entries:
                header.append(raw)
        elif line.startswith("http"):
            if pending is None:
                continue
            j = pending.index(",")
            name = pending[j + 1:].strip()
            attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', pending[:j]))
            entries.append({"extinf": pending, "name": name, "attrs": attrs, "url": line,
                            "comments": comments})
            pending, comments = None, []
    return header, entries


def norm_name(n):
    # (1080p) / [Not 24/7] tags and quality words are dropped; "bangla", "tv", "news" ... stay
    n = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", n)
    n = re.sub(r"\b(hd|sd|fhd|uhd)\b", " ", n.lower())
    return re.sub(r"[^a-z0-9]+", "", n)


def _fetch(url, local_file=""):
    if local_file:
        return open(local_file, encoding="utf-8").read()
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read().decode("utf-8", "ignore")


def _scan(text):
    """Yields (extinf line, url) pairs of an m3u text."""
    lines = text.splitlines()
    for i, l in enumerate(lines):
        if l.startswith("#EXTINF") and i + 1 < len(lines):
            u = lines[i + 1].strip()
            if u.startswith("http"):
                yield l, u


def load_index():
    """Returns {tvg-id: [urls]} from the full public iptv-org index (exact same channel only)."""
    try:
        text = _fetch(INDEX_URL, INDEX_FILE)
    except Exception as e:
        print("iptv-org index not reachable:", e)
        return {}
    by_id = {}
    for l, u in _scan(text):
        m = re.search(r'tvg-id="([^"]+)"', l)
        if m:
            by_id.setdefault(m.group(1).split("@")[0].lower(), []).append(u)
    return by_id


_lang_cache = {}


def load_lang(code):
    """Returns {normalized name: [urls]} from iptv-org's list of ONE language."""
    if code in _lang_cache:
        return _lang_cache[code]
    by_name = {}
    try:
        text = _fetch(LANG_URL.format(code=code), os.path.join(LANG_DIR, code + ".m3u") if LANG_DIR else "")
        for l, u in _scan(text):
            if "," in l:
                nm = norm_name(l.rsplit(",", 1)[1])
                if len(nm) >= 4:
                    by_name.setdefault(nm, []).append(u)
    except Exception as e:
        print(f"iptv-org '{code}' list not reachable:", e)
    _lang_cache[code] = by_name
    return by_name


def sane(old_entries, new_text):
    """Safety gate: the new playlist must keep every channel and every line must be well-formed."""
    lines = [l for l in new_text.splitlines() if l.strip() and not l.startswith("##")]
    pairs = 0
    for i, l in enumerate(lines):
        if l.startswith("#EXTINF"):
            if i + 1 >= len(lines) or not lines[i + 1].startswith("http"):
                return False
            pairs += 1
    names_old = {e["name"].lower() for e in old_entries}
    names_new = set(re.findall(r"^#EXTINF[^\n]*?,(.*)$", new_text, re.M))
    names_new = {n.strip().lower() for n in names_new}
    return pairs >= len(old_entries) and names_old <= names_new


def main():
    header, entries = parse(PLAYLIST)
    if not entries:
        print("playlist empty - nothing to do")
        return 0

    with cf.ThreadPoolExecutor(max_workers=24) as ex:
        results = list(ex.map(lambda e: alive(e["url"]), entries))
    for e, ok in zip(entries, results):
        e["ok"] = ok

    total_ok = sum(results)
    print(f"{total_ok}/{len(entries)} links work")
    if total_ok < len(entries) * 0.15:
        print("Almost nothing works - the runner is probably blocked. No changes written.")
        with open(REPORT, "w", encoding="utf-8") as f:
            f.write("Check skipped: almost every link failed, so the problem is probably the test "
                    "server's network, not the channels. Playlist was not changed.\n")
        return 0

    # group by channel name, keep first-appearance order
    groups = {}
    for e in entries:
        groups.setdefault(e["name"].lower(), []).append(e)

    index = None  # {tvg-id: [urls]}, loaded only if a channel needs a replacement
    known_urls = {e["url"] for e in entries}
    fixed, failing, reordered = [], [], []
    out_entries = []
    for key, grp in groups.items():
        if not any(e["ok"] for e in grp):
            tvg = (grp[0]["attrs"].get("tvg-id") or "").split("@")[0].lower()
            group = (grp[0]["attrs"].get("group-title") or "").strip().lower()
            cands = []
            if group != "fm radio":  # iptv-org has no radio, never "replace" a station with a TV channel
                if index is None:
                    index = load_index()
                found = list(index.get(tvg, [])) if tvg else []
                lang = GROUP_LANG.get(group)
                if lang:  # name match only inside the channel's own language list
                    found += load_lang(lang).get(norm_name(grp[0]["name"]), [])
                for u in found:
                    if u not in known_urls and u not in cands:
                        cands.append(u)
            cands = cands[:8]
            if cands:
                with cf.ThreadPoolExecutor(max_workers=8) as ex:
                    good = [u for u, ok in zip(cands, ex.map(alive, cands)) if ok][:MAX_ADD]
                if good:
                    news = []
                    for u in good:
                        n = dict(grp[0])
                        n["url"], n["ok"], n["comments"] = u, True, []
                        n["extinf"] = grp[0]["extinf"]
                        news.append(n)
                        known_urls.add(u)
                    grp = news + grp
                    fixed.append(grp[0]["name"])
        if not any(e["ok"] for e in grp):
            failing.append(grp[0]["name"])
        ordered = sorted(grp, key=lambda e: 0 if e["ok"] else 1)  # stable: working first
        if [e["url"] for e in ordered] != [e["url"] for e in grp] and grp[0]["name"] not in fixed:
            reordered.append(grp[0]["name"])
        out_entries.extend(ordered)  # never drop your own links

    lines = list(header)
    if lines and lines[-1].strip():
        lines.append("")
    for e in out_entries:
        lines.extend(e.get("comments", []))
        lines.append(e["extinf"])
        lines.append(e["url"])
    new_text = "\n".join(lines) + "\n"
    old_text = open(PLAYLIST, encoding="utf-8").read()
    if new_text != old_text and not sane(entries, new_text):
        print("Safety check failed - playlist NOT changed.")
        new_text = old_text
    if new_text != old_text:
        open(PLAYLIST, "w", encoding="utf-8").write(new_text)
        print("playlist updated")

    stamp = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    rep = [f"## SA-TV channel check - {stamp}", "",
           f"- Working links: **{total_ok} / {len(entries)}**",
           f"- Replaced automatically: **{len(fixed)}**",
           f"- Reordered (working link moved first): **{len(reordered)}**",
           f"- Still failing from the test server: **{len(failing)}**", ""]
    if fixed:
        rep += ["### Replaced automatically"] + [f"- {n}" for n in fixed] + [""]
    if failing:
        rep += ["### Still failing (no working link found)",
                "Some may be India/Bangladesh-only and still work for your users. "
                "Remove or replace them in `playlist/channels.m3u` if they are really dead.", ""]
        rep += [f"- {n}" for n in failing] + [""]
    text = "\n".join(rep)
    open(REPORT, "w", encoding="utf-8").write(text)
    try:  # keep STATUS.md untouched when only the time stamp would change (no useless commits)
        old_status = open(STATUS, encoding="utf-8").read()
    except OSError:
        old_status = ""
    if old_status.split("\n", 1)[1:] != text.split("\n", 1)[1:]:
        open(STATUS, "w", encoding="utf-8").write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
