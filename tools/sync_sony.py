#!/usr/bin/env python3
"""Refresh selected Sony Sports URLs from the public upstream Sony M3U."""
from __future__ import annotations

import os
import re
import sys
import urllib.request
from pathlib import Path

SOURCE_URL = os.environ.get(
    "SONY_SOURCE_URL",
    "https://raw.githubusercontent.com/sportlive18/nnn-pro/main/sony.m3u",
)
PLAYLIST = Path(os.environ.get("SONY_PLAYLIST", "playlist/channels.m3u"))

# Target playlist display name -> accepted names in the upstream sony.m3u.
ALIASES = {
    "Sony Sports 1": {"sony sports 1", "sony sports ten 1", "sony sports ten 1 sd"},
    "Sony Sports 1 HD": {"sony sports 1 hd", "sony sports ten 1 hd"},
    "Sony Sports 2": {"sony sports 2", "sony sports ten 2", "sony sports ten 2 sd"},
    "Sony Sports 2 HD": {"sony sports 2 hd", "sony sports ten 2 hd"},
    "Sony Sports 3 Hindi": {"sony sports 3 hindi", "sony sports ten 3 hindi"},
    "Sony Sports 3 Hindi HD": {"sony sports 3 hindi hd", "sony sports ten 3 hindi hd"},
    "Sony Sports 4 Tamil": {"sony sports 4 tamil", "sony sports ten 4 tamil"},
    "Sony Sports 4 Telugu": {"sony sports 4 telugu", "sony sports ten 4 telugu"},
    "Sony Sports 4 Kannada": {"sony sports 4 kannada", "sony sports ten 4 kannada"},
    "Sony Sports 5": {"sony sports 5", "sony sports ten 5", "sony sports ten 5 sd"},
    "Sony Sports 5 HD": {"sony sports 5 hd", "sony sports ten 5 hd"},
}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s.lower())).strip()


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "SA-TV-Sony-Sync/1.0"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read().decode("utf-8-sig")


def parse(text: str) -> list[tuple[str, str]]:
    found = []
    name = None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF"):
            name = line.rsplit(",", 1)[-1].strip()
        elif line and not line.startswith("#") and name:
            found.append((name, line))
            name = None
    return found


def main() -> int:
    upstream = parse(fetch(SOURCE_URL))
    by_name: dict[str, str] = {}
    for name, url in upstream:
        key = norm(name)
        if key in {alias for aliases in ALIASES.values() for alias in aliases}:
            by_name[key] = url

    # Prefer a URL carrying a query token, then the final occurrence in the source.
    source_urls = {}
    for name, url in upstream:
        key = norm(name)
        if key in {alias for aliases in ALIASES.values() for alias in aliases}:
            if "?" in url or key not in source_urls:
                source_urls[key] = url

    text = PLAYLIST.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    updates, missing = 0, []
    active_target = None
    for i, line in enumerate(lines):
        if line.strip().startswith("#EXTINF"):
            display = line.rsplit(",", 1)[-1].strip()
            active_target = next((target for target in ALIASES if norm(display) == norm(target)), None)
        elif line.strip() and not line.strip().startswith("#") and active_target:
            aliases = ALIASES[active_target]
            replacement = next((source_urls[a] for a in aliases if a in source_urls and "?" in source_urls[a]), None)
            # Do not replace a working URL with an unsigned or missing source URL.
            if replacement:
                if line.strip() != replacement:
                    lines[i] = replacement
                    updates += 1
            else:
                missing.append(active_target)
            active_target = None

    if missing:
        print("No signed source URL found for: " + ", ".join(sorted(set(missing))))
    if updates:
        PLAYLIST.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Updated {updates} Sony Sports link(s).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"Sony sync failed: {exc}", file=sys.stderr)
        sys.exit(1)
