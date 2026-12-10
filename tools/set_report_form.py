#!/usr/bin/env python3
"""Turns a Google Form "pre-filled link" into the 4 report lines of playlist/config.json (no manual JSON editing).

In the pre-filled link, answer the 3 questions with the words  channel , status , info  (in any order).
Accepts: normal link, link with /u/0/ in it, forms.gle short link, link with extra text around it.
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request

raw = os.environ.get("FORM_LINK", "")
found = re.search(r"https?://[^\s\"'<>]+", raw)
link = found.group(0).rstrip(".,;)") if found else ""
if not link:
    sys.exit("No link found. Paste the pre-filled link of your Google Form.")

if link.startswith("https://forms.gle/"):  # short link: follow it to the real address
    try:
        req = urllib.request.Request(link, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            link = r.geturl()
    except Exception as e:
        sys.exit(f"Could not open the short link ({e}). Use 'Get pre-filled link' instead.")

link = re.sub(r"/forms/u/\d+/", "/forms/", link)  # account number part
m = re.match(r"^https://docs\.google\.com/forms/d/e/([A-Za-z0-9_-]+)/(?:viewform|prefill|formResponse)", link)
if not m:
    if re.match(r"^https://docs\.google\.com/forms/d/[A-Za-z0-9_-]+/(?:edit|viewanalytics)", link):
        sys.exit("This is the EDIT link of the form. Open the form, tap the 3 dots (top right) > 'Get pre-filled link', "
                 "fill the 3 answers (channel / status / info), press 'Get link' and paste THAT link.")
    sys.exit("Not a pre-filled form link. It must look like https://docs.google.com/forms/d/e/....../viewform?usp=pp_url&entry.123=channel ... "
             f"(use 'Get pre-filled link'). What I got: {link[:90]}")

pairs = [(k, v) for k, v in urllib.parse.parse_qsl(urllib.parse.urlparse(link).query, keep_blank_values=True)
         if re.fullmatch(r"entry\.\d+", k)]
if len(pairs) < 3:
    sys.exit(f"Only {len(pairs)} answer(s) found in the link. Fill ALL 3 questions (channel / status / info) in the "
             "pre-filled link page, press 'Get link', copy that link again.")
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
