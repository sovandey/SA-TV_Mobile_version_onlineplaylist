#!/usr/bin/env python3
"""
SA-TV: add FM radio stations (tools/wanted_fm.txt) to playlist/channels.m3u, group "FM Radio".

  * stations are searched in radio-browser.info (India only), every station name must contain all search words
  * every stream link is TESTED; only links that really answer are added (max 2 per station)
  * a station already in the playlist is not added again; your own channels are never deleted
  * playlist/ADDED-fm.md shows what was added / not found / not working
"""
import concurrent.futures as cf
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

import check_channels as cc
import add_channels as ac

WANTED_FILE = os.environ.get("WANTED_FILE_FM", "tools/wanted_fm.txt")
ADDED_FILE = os.environ.get("ADDED_FILE_FM", "playlist/ADDED-fm.md")
RADIO_JSON = os.environ.get("RADIO_JSON", "")  # only for offline tests
INCLUDE_UNVERIFIED = os.environ.get("INCLUDE_UNVERIFIED", "false").strip().lower() == "true"
HOSTS = ["https://de1.api.radio-browser.info", "https://nl1.api.radio-browser.info", "https://at1.api.radio-browser.info"]
GROUP = "FM Radio"
MAX_ADD = 2


def read_wanted():
    out, seen = [], set()
    for line in open(WANTED_FILE, encoding="utf-8").read().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, _, words = line.partition("|")
        name = name.strip()
        words = (words.strip() or re.sub(r"[\d.]+", " ", name)).lower().split()
        if name and ac.key(name) not in seen:
            seen.add(ac.key(name))
            out.append((name, words))
    return out


def search(words):
    if RADIO_JSON:
        return json.load(open(RADIO_JSON, encoding="utf-8"))
    q = urllib.parse.urlencode({"name": " ".join(words), "countrycode": "IN", "hidebroken": "true",
                                "order": "votes", "reverse": "true", "limit": 40})
    for host in HOSTS:
        try:
            req = urllib.request.Request(f"{host}/json/stations/search?{q}", headers={"User-Agent": cc.UA})
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8", "ignore"))
        except Exception as e:
            print("radio-browser host failed:", host, e)
    return None


def main():
    wanted = read_wanted()
    header, entries = cc.parse(cc.PLAYLIST)
    if not entries:
        print("playlist empty - nothing to do")
        return 1
    existing = {ac.key(e["name"]) for e in entries}
    known_urls = {e["url"] for e in entries}

    todo, already, notfound, api_down = [], [], [], False
    for name, words in wanted:
        if ac.key(name) in existing:
            already.append(name)
            continue
        res = search(words)
        if res is None:
            api_down = True
            break
        cands, seen = [], set()
        for st in res:
            nm = (st.get("name") or "").lower()
            url = (st.get("url_resolved") or st.get("url") or "").strip()
            if url.startswith("http") and all(w in nm for w in words) and url not in known_urls and url not in seen:
                seen.add(url)
                cands.append((url, (st.get("favicon") or "").strip()))
        (todo if cands else notfound).append((name, cands[:8]) if cands else name)
    if api_down:
        print("radio-browser not reachable - nothing changed")
        return 1

    flat = [(n, u, f) for n, cs in todo for (u, f) in cs]
    with cf.ThreadPoolExecutor(max_workers=16) as ex:
        ok = list(ex.map(lambda t: cc.alive(t[1]), flat))
    ok_map = {(n, u): o for (n, u, _f), o in zip(flat, ok)}

    added, unverified, dead, new_entries = [], [], [], []
    for name, cands in todo:
        good = [(u, f) for u, f in cands if ok_map[(name, u)]][:MAX_ADD]
        flag = False
        if not good:
            if INCLUDE_UNVERIFIED:
                good, flag = [cands[0]], True
            else:
                dead.append(name)
                continue
        for u, f in good:
            logo = f' tvg-logo="{f}"' if f and '"' not in f else ""
            new_entries.append({"extinf": f'#EXTINF:-1{logo} group-title="{GROUP}",{name}', "url": u})
            known_urls.add(u)
        (unverified if flag else added).append(name)

    lines = list(header)
    if lines and lines[-1].strip():
        lines.append("")
    for e in entries:
        lines.extend(e.get("comments", []))
        lines.append(e["extinf"])
        lines.append(e["url"])
    if new_entries:
        lines.append(f"# --- FM Radio stations added {time.strftime('%Y-%m-%d', time.gmtime())} ---")
        for e in new_entries:
            lines.append(e["extinf"])
            lines.append(e["url"])
    new_text = "\n".join(lines) + "\n"
    if new_text != open(cc.PLAYLIST, encoding="utf-8").read():
        if ac.safe(entries, new_text):
            open(cc.PLAYLIST, "w", encoding="utf-8").write(new_text)
            print("playlist updated")
        else:
            print("Safety check failed - playlist NOT changed.")
            return 1

    stamp = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    rep = [f"## SA-TV: FM radio stations - {stamp}", "", f"- Wanted: **{len(wanted)}**",
           f"- Added, stream tested and works: **{len(added)}**",
           f"- Added but NOT verified (include_unverified): **{len(unverified)}**",
           f"- Already in the playlist (skipped): **{len(already)}**",
           f"- Found but no stream answers from the test server (not added): **{len(dead)}**",
           f"- Not found in radio-browser: **{len(notfound)}**", ""]
    for title, names in (("Added (tested)", added), ("Added but not verified", unverified),
                         ("Already in the playlist", already), ("Found but not working", dead),
                         ("Not found", notfound)):
        if names:
            rep += [f"### {title}"] + [f"- {n}" for n in names] + [""]
    text = "\n".join(rep)
    open(ADDED_FILE, "w", encoding="utf-8").write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
