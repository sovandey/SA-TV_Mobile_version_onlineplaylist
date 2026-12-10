#!/usr/bin/env python3
"""Writes a new notification into playlist/config.json. The app shows it on every phone within a few hours."""
import json
import os
import sys

title = os.environ.get("TITLE", "").strip()
text = os.environ.get("MESSAGE", "").strip()
url = os.environ.get("URL", "").strip()
if not title:
    sys.exit("Title is empty")
if len(title) > 60 or len(text) > 300:
    sys.exit("Title max 60 letters, message max 300 letters")
if url and not url.startswith("https://"):
    sys.exit("Link must start with https://")

path = "playlist/config.json"
cfg = json.load(open(path, encoding="utf-8"))
cfg["noticeId"] = int(cfg.get("noticeId", 0)) + 1
cfg["noticeTitle"], cfg["noticeText"], cfg["noticeUrl"] = title, text, url
json.dump(cfg, open(path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
open(path, "a").write("\n")
print("Notification", cfg["noticeId"], "saved")
