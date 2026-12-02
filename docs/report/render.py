"""Render report.docx to PDF and record the page of every heading/caption
(pages.json), counted from the first page of Chapter 1 (= page 1)."""
import json
import re
import subprocess
import sys

SKILL = sys.argv[1]
subprocess.run(["python3", f"{SKILL}/scripts/office/soffice.py", "--headless", "--convert-to", "pdf", "report.docx"],
               check=True, capture_output=True)
txt = subprocess.run(["pdftotext", "-layout", "report.pdf", "-"], capture_output=True, text=True).stdout
pages = txt.split("\f")
norm = lambda s: re.sub(r"\s+", " ", s).strip()
P = [norm(p) for p in pages]
idx = json.load(open("index.json"))

start = next(i for i, p in enumerate(P) if p.startswith("1. Introduction") or " 1. Introduction " in p[:200]
             and "TABLE OF CONTENTS" not in p)
out = {}
missing = []
def find(key, text, n=45):
    probe = norm(text)[:n]
    for i in range(start, len(P)):
        if probe in P[i]:
            out[key] = i - start + 1
            return
    missing.append(text)

for h in idx["headings"]:
    find("H:" + h, h)
for f in idx["figures"]:
    find("F:" + f, f)
for t in idx["tables"]:
    find("T:" + t, t)
json.dump(out, open("pages.json", "w"), indent=1)
print(f"pdf pages: {len(P)}; chapter 1 starts at physical page {start + 1}; found {len(out)}; missing {len(missing)}")
for m in missing:
    print("  missing:", m)
