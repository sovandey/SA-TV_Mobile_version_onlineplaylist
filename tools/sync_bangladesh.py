#!/usr/bin/env python3
"""
SA-TV: keep the "Bangladesh" group up to date from iptv-org's public Bangladesh list. Runs every hour.

  * every channel of https://iptv-org.github.io/iptv/countries/bd.m3u that is NOT in your playlist yet is tested;
    it is added (group "Bangladesh", max 2 links, best quality first) ONLY if a link really plays
  * a Bangladesh channel of yours whose links ALL fail the test gets a tested working iptv-org link put FIRST
    (your old links stay as backups; nothing is ever deleted)
  * channels with "[Not 24/7]" and adult channels are skipped
  * playlist/SYNC-BD.md shows what happened

The test server is in the USA: a link that only works inside Bangladesh can not pass the test, so it is not added.
"""
import os

os.environ.setdefault("ADD_GROUP", "Bangladesh")  # must be set before add_channels is imported

import collections
import concurrent.futures as cf
import re
import sys
import time

import add_channels as ac
import check_channels as cc

SOURCE_URL = os.environ.get("BD_SOURCE_URL", "https://iptv-org.github.io/iptv/countries/bd.m3u")
SOURCE_FILE = os.environ.get("BD_SOURCE_FILE", "")      # only for offline tests
REPORT = os.environ.get("BD_REPORT", "playlist/SYNC-BD.md")
MAX_LINKS = 2
MAX_NEW = int(os.environ.get("BD_MAX_NEW", "150"))      # safety: at most N brand-new channels per run
GROUP = os.environ.get("ADD_GROUP", "Bangladesh")


def tvg_base(attrs_or_extinf):
    m = re.search(r'tvg-id="([^"]*)"', attrs_or_extinf)
    return (m.group(1).split("@")[0].strip().lower() if m else "")


def read_source():
    """{channel key: {"name", "tvg", "extinf", "urls": [(quality, url)]}}"""
    text = cc._fetch(SOURCE_URL, SOURCE_FILE)
    out = collections.OrderedDict()
    for extinf, url in cc._scan(text):
        if "," not in extinf:
            continue
        raw = extinf.rsplit(",", 1)[1].strip()
        grp = re.search(r'group-title="([^"]*)"', extinf)
        if re.search(r"not 24/7", raw, re.I) or (grp and re.search(r"xxx|adult", grp.group(1), re.I)):
            continue
        name = ac.clean(raw)
        k = ac.key(name)
        if not k:
            continue
        d = out.setdefault(k, {"name": name, "tvg": tvg_base(extinf), "extinf": extinf, "urls": []})
        q = ac.quality(raw)
        best_before = max([x for x, _ in d["urls"]], default=-1)
        if url not in [u for _, u in d["urls"]]:
            d["urls"].append((q, url))
        if q > best_before:  # keep the extinf (logo, id) of the best quality
            d["extinf"] = extinf
    for d in out.values():
        d["urls"].sort(key=lambda t: -t[0])
    return out


def main():
    try:
        source = read_source()
    except Exception as e:
        print("iptv-org Bangladesh list not reachable - nothing changed:", e)
        return 1
    if not source:
        print("iptv-org Bangladesh list is empty - nothing changed")
        return 1
    header, entries = cc.parse(cc.PLAYLIST)
    if not entries:
        print("playlist empty - nothing to do")
        return 0

    groups = collections.OrderedDict()
    for e in entries:
        groups.setdefault(ac.key(e["name"]), []).append(e)
    by_tvg = {}
    for k, grp in groups.items():
        for e in grp:
            t = tvg_base(e["extinf"])
            if t and not t.startswith("local."):
                by_tvg.setdefault(t, k)
    known_urls = {e["url"] for e in entries}

    new_keys, check_keys = [], []
    for sk, d in source.items():
        mine = sk if sk in groups else by_tvg.get(d["tvg"]) if d["tvg"] and not d["tvg"].startswith("local.") else None
        if mine is None:
            new_keys.append(sk)
        else:
            g = (groups[mine][0]["attrs"].get("group-title") or "").strip().lower()
            if g == GROUP.lower():
                check_keys.append((sk, mine))

    # 1) which of your Bangladesh channels have NO working link at all?
    my_urls = sorted({e["url"] for sk, mk in check_keys for e in groups[mk]})
    with cf.ThreadPoolExecutor(max_workers=24) as ex:
        alive_my = dict(zip(my_urls, ex.map(cc.alive, my_urls)))
    broken = [(sk, mk) for sk, mk in check_keys if not any(alive_my[e["url"]] for e in groups[mk])]

    # 2) test the iptv-org links we might use
    todo = {}
    for sk in new_keys[:MAX_NEW]:
        todo[sk] = [u for _, u in source[sk]["urls"] if u not in known_urls][:6]
    for sk, mk in broken:
        todo[sk] = [u for _, u in source[sk]["urls"] if u not in known_urls][:6]
    flat = sorted({u for urls in todo.values() for u in urls})
    with cf.ThreadPoolExecutor(max_workers=24) as ex:
        alive_new = dict(zip(flat, ex.map(cc.alive, flat)))

    added, replaced, dead_new, dead_no_fix = [], [], [], []
    new_entries = []
    for sk in new_keys[:MAX_NEW]:
        good = [u for u in todo[sk] if alive_new.get(u)][:MAX_LINKS]
        if not good:
            dead_new.append(source[sk]["name"])
            continue
        for u in good:
            new_entries.append({"extinf": ac.new_extinf(source[sk]["name"], source[sk]["extinf"]), "name": source[sk]["name"],
                                "attrs": {}, "url": u, "comments": []})
            known_urls.add(u)
        added.append(source[sk]["name"])
    for sk, mk in broken:
        good = [u for u in todo.get(sk, []) if alive_new.get(u)][:MAX_LINKS]
        if not good:
            dead_no_fix.append(groups[mk][0]["name"])
            continue
        first = groups[mk][0]
        news = []
        for u in good:
            n = dict(first)
            n["url"], n["comments"] = u, []
            news.append(n)
            known_urls.add(u)
        groups[mk] = news + groups[mk]
        replaced.append(groups[mk][0]["name"])

    changed = bool(added or replaced)
    if changed:
        lines = list(header)
        if lines and lines[-1].strip():
            lines.append("")
        for grp in groups.values():
            for e in grp:
                lines.extend(e.get("comments", []))
                lines.append(e["extinf"])
                lines.append(e["url"])
        if new_entries:
            lines.append(f"# --- Bangladesh channels from iptv-org {time.strftime('%Y-%m-%d', time.gmtime())} ---")
            for e in new_entries:
                lines.append(e["extinf"])
                lines.append(e["url"])
        new_text = "\n".join(lines) + "\n"
        if cc.sane(entries, new_text):
            open(cc.PLAYLIST, "w", encoding="utf-8").write(new_text)
            print("playlist updated")
        else:
            print("Safety check failed - playlist NOT changed.")

    stamp = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    rep = [f"## SA-TV Bangladesh sync - {stamp}", "",
           f"- Channels in iptv-org's Bangladesh list: **{len(source)}**",
           f"- Already in your playlist: **{len(source) - len(new_keys)}**",
           f"- New channels added (link tested, works): **{len(added)}**",
           f"- New channels skipped (no working link from the test server): **{len(dead_new)}**",
           f"- Your Bangladesh channels fixed (new working link first): **{len(replaced)}**",
           f"- Your Bangladesh channels with no working link and no replacement: **{len(dead_no_fix)}**", ""]
    for title, names in (("Added", added), ("Fixed (new link first, old links kept as backup)", replaced),
                         ("Broken, no replacement found (maybe works only inside Bangladesh)", dead_no_fix)):
        if names:
            rep += [f"### {title}"] + [f"- {n}" for n in names] + [""]
    text = "\n".join(rep)
    try:
        old = open(REPORT, encoding="utf-8").read()
    except OSError:
        old = ""
    if old.split("\n", 1)[1:] != text.split("\n", 1)[1:]:
        open(REPORT, "w", encoding="utf-8").write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
