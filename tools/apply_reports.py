#!/usr/bin/env python3
"""
SA-TV: use the "Is this channel working? Yes / No" answers of your REAL users to fix the playlist.

The GitHub test server is in the USA, so it can not tell if a Bangladesh / India-only channel works for your users.
Your users can. This tool reads the answers (Google Sheet published as CSV), and for every channel that many users
reported "Not working":
  * looks for other links of the same channel (same tvg-id, or the same name in iptv-org's Bengali / Hindi list,
    or in tools/sources.txt), TESTS them, and puts up to 2 working links FIRST;
  * your old links stay as backups (the app tries the next link by itself), nothing is ever deleted.
playlist/REPORTS.md shows what the users reported and what was done.
Fake reports can not hurt: the worst case is that a tested working link is tried first.
"""
import collections
import concurrent.futures as cf
import csv
import datetime
import io
import os
import re
import sys
import time

import check_channels as cc
import add_channels as ac

CSV_URL = os.environ.get("REPORTS_CSV_URL", "").strip()
CSV_LOCAL = os.environ.get("REPORTS_CSV_FILE", "")          # only for offline tests
OUT = os.environ.get("REPORTS_OUT", "playlist/REPORTS.md")
DAYS = int(os.environ.get("REPORT_DAYS", "14"))             # only the last N days count
MIN_REPORTS = int(os.environ.get("MIN_REPORTS", "3"))       # at least N "Not working" answers
RATIO = float(os.environ.get("REPORT_RATIO", "2"))          # and N times more "No" than "Yes"
INCLUDE_UNVERIFIED = os.environ.get("INCLUDE_UNVERIFIED", "false").strip().lower() == "true"
MAX_ADD = 2
DATE_FORMATS = ["%d/%m/%Y %H:%M:%S", "%m/%d/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y", "%m/%d/%Y"]


def parse_time(s):
    s = (s or "").strip()
    for f in DATE_FORMATS:
        try:
            return datetime.datetime.strptime(s, f)
        except ValueError:
            pass
    return None


def read_reports(text):
    """Returns {channel key: {"name", "bad", "good"}} for the last DAYS days."""
    rows = list(csv.reader(io.StringIO(text)))
    if len(rows) < 2:
        return {}
    head = [h.strip().lower() for h in rows[0]]

    def col(*words):
        for i, h in enumerate(head):
            if any(w in h for w in words):
                return i
        return None

    c_ch = col("channel")
    c_st = col("status")
    if c_ch is None:
        c_ch = 1
    if c_st is None:  # find the column that holds the Working / Not working words
        for i in range(len(head)):
            if i != c_ch and any((r[i].strip().lower() in ("working", "not working") if len(r) > i else False) for r in rows[1:]):
                c_st = i
                break
    if c_st is None:
        return {}
    cutoff = datetime.datetime.now() - datetime.timedelta(days=DAYS)
    out = {}
    for r in rows[1:]:
        if len(r) <= max(c_ch, c_st):
            continue
        name = r[c_ch].strip()
        status = r[c_st].strip().lower()
        if not name or status not in ("working", "not working", "yes", "no"):
            continue
        t = parse_time(r[0]) if r else None
        if t is not None and t < cutoff:
            continue
        d = out.setdefault(ac.key(name), {"name": name, "bad": 0, "good": 0})
        if status in ("not working", "no"):
            d["bad"] += 1
        else:
            d["good"] += 1
    return out


def build_pool():
    """{exact key: [urls]}, {key without HD: [urls]} from iptv-org Bengali + Hindi lists and tools/sources.txt."""
    exact, nohd = {}, {}

    def add(text, only_india=False):
        for extinf, url in cc._scan(text):
            if "," not in extinf:
                continue
            if only_india:
                m = re.search(r'tvg-id="([^"]*)"', extinf)
                if not (m and m.group(1).split("@")[0].lower().endswith((".in", ".bd"))):
                    continue
            nm = ac.clean(extinf.rsplit(",", 1)[1].strip())
            exact.setdefault(ac.key(nm), []).append(url)
            nohd.setdefault(ac.key_nohd(nm), []).append(url)

    for code in ("ben", "hin"):
        local = os.path.join(cc.LANG_DIR, code + ".m3u") if cc.LANG_DIR else ""
        try:
            add(cc._fetch(cc.LANG_URL.format(code=code), local))
        except Exception as e:
            print(f"iptv-org '{code}' list not reachable:", e)
    for src in ac.read_sources():
        try:
            text = open(src[5:], encoding="utf-8").read() if src.startswith("file:") else cc._fetch(src)
            add(text, only_india=src.rstrip("/").endswith("/index.m3u"))
        except Exception as e:
            print("source not reachable, skipped:", src, e)
    return exact, nohd


def main():
    if not CSV_URL and not CSV_LOCAL:
        print("REPORTS_CSV_URL is not set - nothing to do (see UPDATE-GUIDE.md section 30).")
        return 0
    try:
        reports = read_reports(cc._fetch(CSV_URL, CSV_LOCAL))
    except Exception as e:
        print("could not read the reports sheet:", e)
        return 1
    header, entries = cc.parse(cc.PLAYLIST)
    if not entries:
        print("playlist empty - nothing to do")
        return 0

    suspects = {k: v for k, v in reports.items() if v["bad"] >= MIN_REPORTS and v["bad"] >= RATIO * v["good"]}
    groups = collections.OrderedDict()
    for e in entries:
        groups.setdefault(ac.key(e["name"]), []).append(e)

    known_urls = {e["url"] for e in entries}
    pool = None
    index = None
    replaced, unverified, no_cand, not_in_list = [], [], [], []
    for k, v in suspects.items():
        grp = groups.get(k)
        if not grp:
            not_in_list.append(v["name"])
            continue
        first = grp[0]
        group = (first["attrs"].get("group-title") or "").strip().lower()
        if group == "fm radio":  # iptv-org has no radio
            no_cand.append(v["name"])
            continue
        if pool is None:
            pool = build_pool()
        exact, nohd = pool
        tvg = (first["attrs"].get("tvg-id") or "").split("@")[0].lower()
        found = []
        if tvg:
            if index is None:
                index = cc.load_index()
            found += index.get(tvg, [])
        found += exact.get(ac.key(first["name"]), [])
        if not re.search(r"\bhd\b", first["name"].lower()):
            found += nohd.get(ac.key_nohd(first["name"]), [])
        cands = []
        for u in found:
            if u not in known_urls and u not in cands:
                cands.append(u)
        cands = cands[:8]
        if not cands:
            no_cand.append(v["name"])
            continue
        with cf.ThreadPoolExecutor(max_workers=8) as ex:
            good = [u for u, ok in zip(cands, ex.map(cc.alive, cands)) if ok][:MAX_ADD]
        flag = False
        if not good and INCLUDE_UNVERIFIED:
            good, flag = [cands[0]], True
        if not good:
            no_cand.append(v["name"])
            continue
        news = []
        for u in good:
            n = dict(first)
            n["url"], n["comments"] = u, []
            news.append(n)
            known_urls.add(u)
        groups[k] = news + grp
        (unverified if flag else replaced).append(v["name"])

    lines = list(header)
    if lines and lines[-1].strip():
        lines.append("")
    for grp in groups.values():
        for e in grp:
            lines.extend(e.get("comments", []))
            lines.append(e["extinf"])
            lines.append(e["url"])
    new_text = "\n".join(lines) + "\n"
    old_text = open(cc.PLAYLIST, encoding="utf-8").read()
    # grouping by name can move a channel's links together; compare as sets so only real changes are written
    if replaced or unverified:
        if cc.sane(entries, new_text):
            open(cc.PLAYLIST, "w", encoding="utf-8").write(new_text)
            print("playlist updated")
        else:
            print("Safety check failed - playlist NOT changed.")

    stamp = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    rep = [f"## SA-TV user reports - {stamp}", "",
           f"- Reports counted (last {DAYS} days): **{sum(v['bad'] + v['good'] for v in reports.values())}** for **{len(reports)}** channels",
           f"- Channels users call broken (>= {MIN_REPORTS} 'Not working'): **{len(suspects)}**",
           f"- New working link put first: **{len(replaced)}**",
           f"- New link put first but NOT verified: **{len(unverified)}**",
           f"- No replacement found: **{len(no_cand)}**", ""]
    top = sorted(reports.values(), key=lambda v: -v["bad"])[:15]
    if top:
        rep += ["### Most reported channels (Not working / Working)"]
        rep += [f"- {v['name']}: {v['bad']} / {v['good']}" for v in top] + [""]
    for title, names in (("Replaced (new link first, old links kept as backup)", replaced),
                         ("Put first but not verified", unverified),
                         ("Broken for users, no replacement found (fix or remove it yourself)", no_cand),
                         ("Reported but not in your playlist (comes from the automatic list)", not_in_list)):
        if names:
            rep += [f"### {title}"] + [f"- {n}" for n in names] + [""]
    text = "\n".join(rep)
    try:
        old = open(OUT, encoding="utf-8").read()
    except OSError:
        old = ""
    if old.split("\n", 1)[1:] != text.split("\n", 1)[1:]:
        open(OUT, "w", encoding="utf-8").write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
