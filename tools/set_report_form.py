#!/usr/bin/env python3
"""Turns a Google Form "pre-filled link" into the 4 report lines of playlist/config.json (no manual JSON editing).

In the pre-filled link, answer the 3 questions with the words  channel , status , info  (in any order).
"""
import json
import os
import re
import sys
import urllib.parse

link = os.environ.get("FORM_LINK", "").strip()
m = re.match(r"^https://docs\.google\.com/forms/d/e/([A-Za-z0-9_-]+)/viewform", link)
if not m:
    sys.exit("The link must start with https://docs.google.com/forms/d/e/FORM_ID/viewform  (use 'Get pre-filled link' in Google Forms)")
pairs = [(k, v) for k, v in urllib.parse.parse_qsl(urllib.parse.urlparse(link).query, keep_blank_values=True)
         if re.fullmatch(r"entry\.\d+", k)]
if len(pairs) < 3:
    sys.exit("Fill ALL 3 questions in the pre-filled link (channel / status / info), then copy the link again.")
by_value = {v.strip().lower(): k for k, v in pairs}
if {"channel", "status", "info"} <= set(by_value):
    ch, st, inf = by_value["channel"], by_value["status"], by_value["info"]
else:  # fall back to the order of the questions
    ch, st, inf = pairs[0][0], pairs[1][0], pairs[2][0]

path = "playlist/config.json"
cfg = json.load(open(path, encoding="utf-8"))
cfg["reportUrl"] = f"https://docs.google.com/forms/d/e/{m.group(1)}/formResponse"
cfg["reportEntryChannel"], cfg["reportEntryStatus"], cfg["reportEntryInfo"] = ch, st, inf
json.dump(cfg, open(path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
open(path, "a").write("\n")
print("Report form saved:", cfg["reportUrl"], ch, st, inf)
