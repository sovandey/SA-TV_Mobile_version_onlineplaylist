#!/usr/bin/env python3
"""
SA-TV: add a wanted list of channels (tools/wanted_hindi.txt) to playlist/channels.m3u.

  * candidates come from iptv-org's list for the group (Hindi language list, or the Kids category list) (and, as a fallback, Indian entries of the full index)
  * the channel NAME must match exactly (HD / non-HD are kept apart), so no wrong channel is added
  * every candidate link is TESTED (HLS manifest + first segment); only links that really play are added
    (max 2 per channel: first link + one backup)
  * a channel that is already in the playlist is NOT added again
  * exact duplicate lines (same channel name + same link) already in the playlist are removed
  * your own channels are never deleted; the file is checked before saving
  * playlist/ADDED.md lists what was added, what was not found and what could not be verified

GitHub servers are in the USA: an India-only stream may fail the test there. Run the workflow with
"include_unverified" ticked to add the best candidate of those channels too (marked in ADDED.md).
"""
import collections
import concurrent.futures as cf
import os
import re
import sys
import time

import check_channels as cc

WANTED_FILE = os.environ.get("WANTED_FILE", "tools/wanted_hindi.txt")
ADDED_FILE = os.environ.get("ADDED_FILE", "playlist/ADDED.md")
SOURCES_FILE = os.environ.get("SOURCES_FILE", "tools/sources.txt")
GROUP = os.environ.get("ADD_GROUP", "Hindi")
LANG_CODE = os.environ.get("ADD_LANG", "hin")
INCLUDE_UNVERIFIED = os.environ.get("INCLUDE_UNVERIFIED", "false").strip().lower() == "true"
MAX_ADD = 2
# ADD_PICK="Movies:20,Entertainment:30": also pick N working channels of these iptv-org categories
PICKS = []
for _p in os.environ.get("ADD_PICK", "").split(","):
    _c, _, _n = _p.partition(":")
    if _c.strip() and _n.strip().isdigit():
        PICKS.append((_c.strip(), int(_n.strip())))


def clean(name):
    """iptv-org names look like 'Aaj Tak (1080p) [Not 24/7]': drop the (..) and [..] parts."""
    return re.sub(r"\s+", " ", re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", name)).strip()


def quality(raw_name):
    m = re.search(r"(\d{3,4})p", raw_name)
    return int(m.group(1)) if m else 0


def key(name):
    """Exact-name key: HD stays in the key, '&' becomes 'and' ('&TV' -> 'andtv')."""
    return re.sub(r"[^a-z0-9]+", "", name.lower().replace("&", "and"))


def key_nohd(name):
    n = re.sub(r"\b(hd|sd|fhd|uhd)\b", " ", name.lower().replace("&", "and"))
    return re.sub(r"[^a-z0-9]+", "", n)


def read_wanted():
    seen, out = set(), []
    for line in open(WANTED_FILE, encoding="utf-8").read().splitlines():
        n = line.strip()
        if n and key(n) not in seen:
            seen.add(key(n))
            out.append(n)
    return out


def read_sources():
    try:
        lines = open(SOURCES_FILE, encoding="utf-8").read().splitlines()
    except OSError:
        return [cc.INDEX_URL]
    return [l.strip() for l in lines if l.strip() and not l.strip().startswith("#")]


def build_pool():
    """{exact key: [(url, extinf, quality)]} and {nohd key: [...]} from iptv-org's Hindi list first,
    then every URL in tools/sources.txt (the big iptv-org index is used for Indian channels only)."""
    texts = []
    lang_file = os.path.join(cc.LANG_DIR, LANG_CODE + ".m3u") if cc.LANG_DIR else ""
    list_url = os.environ.get("ADD_LIST_URL") or cc.LANG_URL.format(code=LANG_CODE)  # main list for this group
    texts.append((cc._fetch(list_url, lang_file), False))
    for src in read_sources():
        try:
            if src.startswith("file:"):  # only for offline tests
                text = open(src[5:], encoding="utf-8").read()
            else:
                text = cc._fetch(src)
            texts.append((text, src.rstrip("/").endswith("/index.m3u")))
        except Exception as e:
            print("source not reachable, skipped:", src, e)
    exact, nohd, names, main = {}, {}, [], []
    for idx, (text, only_india) in enumerate(texts):
        for extinf, url in cc._scan(text):
            if "," not in extinf:
                continue
            m = re.search(r'tvg-id="([^"]*)"', extinf)
            tid = (m.group(1) if m else "").split("@")[0].lower()
            if only_india and not tid.endswith(".in"):
                continue  # the big index is only a fallback and only for Indian channels
            raw = extinf.rsplit(",", 1)[1].strip()
            nm = clean(raw)
            names.append(nm)
            if idx == 0:
                main.append((url, extinf))  # the main (Hindi) list, used for the category picks
            q = quality(raw)
            feed = (m.group(1).split("@")[1].lower() if m and "@" in m.group(1) else "")
            # iptv-org marks HD streams with tvg-id "...@HD": register them as "<name> HD"
            exact_key = key(nm + " HD") if feed == "hd" and not re.search(r"\bhd\b", nm.lower()) else key(nm)
            exact.setdefault(exact_key, []).append((url, extinf, q))
            nohd.setdefault(key_nohd(nm), []).append((url, extinf, q))
    return exact, nohd, names, main


def candidates_for(name, exact, nohd, known_urls):
    found = list(exact.get(key(name), []))
    if not found and not re.search(r"\bhd\b", name.lower()):
        found = list(nohd.get(key_nohd(name), []))  # plain name wanted: any quality will do
    # an "X HD" name is only matched by a real HD entry, so SD and HD never get mixed up
    found.sort(key=lambda t: -t[2])  # best quality first
    out, seen = [], set()
    for url, extinf, _q in found:
        if url not in known_urls and url not in seen:
            seen.add(url)
            out.append((url, extinf))
    return out[:8]


def new_extinf(name, cand_extinf):
    attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', cand_extinf.rsplit(",", 1)[0]))
    parts = ["#EXTINF:-1"]
    if attrs.get("tvg-id"):
        parts.append(f'tvg-id="{attrs["tvg-id"]}"')
    if attrs.get("tvg-logo"):
        parts.append(f'tvg-logo="{attrs["tvg-logo"]}"')
    parts.append(f'group-title="{GROUP}"')
    return " ".join(parts) + "," + name


def safe(old_entries, new_text):
    """Every old channel must still be there and every entry must be well-formed."""
    lines = [l for l in new_text.splitlines() if l.strip() and not l.startswith("##")]
    for i, l in enumerate(lines):
        if l.startswith("#EXTINF") and (i + 1 >= len(lines) or not lines[i + 1].startswith("http")):
            return False
    new_names = {n.strip().lower() for n in re.findall(r"^#EXTINF[^\n]*?,(.*)$", new_text, re.M)}
    return {e["name"].lower() for e in old_entries} <= new_names


def main():
    wanted = read_wanted()
    header, entries = cc.parse(cc.PLAYLIST)
    if not entries:
        print("playlist empty - nothing to do")
        return 1
    try:
        exact, nohd, pool_names, main_list = build_pool()
    except Exception as e:
        print("iptv-org Hindi list not reachable - nothing changed:", e)
        return 1

    # 1) remove exact duplicates (same channel name + same link) that are already in the playlist
    kept, seen_pairs, removed = [], set(), []
    for e in entries:
        pair = (e["name"].lower(), e["url"])
        if pair in seen_pairs:
            removed.append(e["name"])
            continue
        seen_pairs.add(pair)
        kept.append(e)

    existing = {key(e["name"]) for e in kept}
    known_urls = {e["url"] for e in kept}
    already, notfound, todo = [], [], []
    for w in wanted:
        if key(w) in existing:
            already.append(w)
            continue
        cands = candidates_for(w, exact, nohd, known_urls)
        (todo if cands else notfound).append((w, cands) if cands else w)

    todo.sort(key=lambda t: 0 if re.search(r"\bhd\b", t[0].lower()) else 1)  # HD names pick their link first
    # 2) test every candidate link
    flat = [(w, u, x) for w, cands in todo for (u, x) in cands]
    with cf.ThreadPoolExecutor(max_workers=24) as ex:
        alive = list(ex.map(lambda t: cc.alive(t[1]), flat))
    ok_map = {}
    for (w, u, x), ok in zip(flat, alive):
        ok_map[(w, u)] = ok

    added, unverified, dead, shared = [], [], [], []
    new_entries = []
    for w, cands in todo:
        good = [(u, x) for u, x in cands if ok_map[(w, u)]][:MAX_ADD]
        flag = ""
        if not good:
            if INCLUDE_UNVERIFIED:
                good, flag = [cands[0]], "unverified"
            else:
                dead.append(w)
                continue
        put = 0
        for u, x in good:
            if u in known_urls:
                continue
            known_urls.add(u)
            put += 1
            new_entries.append({"extinf": new_extinf(w, x), "name": w, "url": u, "comments": []})
        if not put:
            shared.append(w)  # its only working link already belongs to another channel
        else:
            (unverified if flag else added).append(w)

    # 2b) pick N working channels of a category (Movies / Entertainment ...) from the main list
    groups_seen = collections.Counter()
    for _u, _x in main_list:
        _g = re.search(r'group-title="([^"]*)"', _x)
        groups_seen[_g.group(1) if _g else "(none)"] += 1
    existing |= {key(e["name"]) for e in new_entries}
    picked, picked_unver = {}, {}
    for cat, n in PICKS:
        best = {}
        for url, extinf in main_list:
            g = re.search(r'group-title="([^"]*)"', extinf)
            if not g or cat.lower() not in g.group(1).lower() or "," not in extinf:
                continue
            raw = extinf.rsplit(",", 1)[1].strip()
            if re.search(r"not 24/7|geo-?blocked", raw, re.I):
                continue
            nm = clean(raw)
            k = key(nm)
            if not k or k in existing or url in known_urls:
                continue
            q = quality(raw)
            if k not in best or q > best[k][0]:
                best[k] = (q, nm, url, extinf)
        ranked = sorted(best.values(), key=lambda t: (-t[0], t[1].lower()))[: n * 3]
        with cf.ThreadPoolExecutor(max_workers=24) as ex:
            oks = list(ex.map(lambda t: cc.alive(t[2]), ranked))
        good = [t for t, ok in zip(ranked, oks) if ok][:n]
        unver = []
        if len(good) < n and INCLUDE_UNVERIFIED:
            unver = [t for t, ok in zip(ranked, oks) if not ok][: n - len(good)]
        for _q, nm, url, extinf in good + unver:
            known_urls.add(url)
            existing.add(key(nm))
            new_entries.append({"extinf": new_extinf(nm, extinf), "name": nm, "url": url, "comments": []})
        picked[cat] = [t[1] for t in good]
        picked_unver[cat] = [t[1] for t in unver]

    # 3) write the playlist
    lines = list(header)
    if lines and lines[-1].strip():
        lines.append("")
    for e in kept:
        lines.extend(e.get("comments", []))
        lines.append(e["extinf"])
        lines.append(e["url"])
    if new_entries:
        lines.append(f"# --- {GROUP} channels added {time.strftime('%Y-%m-%d', time.gmtime())} ---")
        for e in new_entries:
            lines.append(e["extinf"])
            lines.append(e["url"])
    new_text = "\n".join(lines) + "\n"
    old_text = open(cc.PLAYLIST, encoding="utf-8").read()
    if new_text != old_text:
        if safe(entries, new_text):
            open(cc.PLAYLIST, "w", encoding="utf-8").write(new_text)
            print("playlist updated")
        else:
            print("Safety check failed - playlist NOT changed.")
            return 1

    similar = {}
    for w in notfound:
        kw = key_nohd(w)
        hits = []
        for pn in pool_names:
            kp = key_nohd(pn)
            if len(kw) >= 4 and len(kp) >= 4 and (kw in kp or kp in kw) and pn not in hits:
                hits.append(pn)
        if hits:
            similar[w] = hits[:3]

    # 4) report
    stamp = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    rep = [f"## SA-TV: wanted channels added - {stamp}", "",
           f"- Wanted: **{len(wanted)}**",
           f"- Added, link tested and works: **{len(added)}**",
           f"- Added but NOT verified (include_unverified): **{len(unverified)}**",
           f"- Already in the playlist (skipped): **{len(already)}**",
           f"- Skipped, its only link is already used by another channel: **{len(shared)}**",
           f"- Link found but no link works from the test server (not added): **{len(dead)}**",
           f"- No link found in iptv-org (not added): **{len(notfound)}**",
           f"- Exact duplicate lines removed: **{len(removed)}**", ""]
    for title, names in (("Added (tested)", added), ("Added but not verified", unverified),
                         ("Already in the playlist", already),
                         ("Skipped: same stream as another channel", shared),
                         ("Link found but dead from the test server (maybe India-only)", dead),
                         ("No link found", notfound), ("Duplicate lines removed", removed)):
        if names:
            rep += [f"### {title}"] + [f"- {n}" for n in names] + [""]
    for cat, names in picked.items():
        rep += [f"### Picked from category '{cat}': {len(names)} tested + {len(picked_unver[cat])} not verified"]
        rep += [f"- {n}" for n in names] + [f"- {n}  (not verified)" for n in picked_unver[cat]] + [""]
    if PICKS:
        rep += ["### Categories (group-title) found in the main list"]
        rep += [f"- {g}: {c}" for g, c in groups_seen.most_common(15)] + [""]
    if similar:
        rep += ["### Similar names found in iptv-org (rename the wanted name to match exactly, then run again)"]
        rep += [f"- {w}  ->  {', '.join(v)}" for w, v in similar.items()] + [""]
    rep += ["### Debug", f"- iptv-org names read: **{len(pool_names)}**",
            "- first names: " + ", ".join(pool_names[:12]), ""]
    text = "\n".join(rep)
    open(ADDED_FILE, "w", encoding="utf-8").write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
