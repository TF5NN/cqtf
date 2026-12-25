#!/usr/bin/env python3
"""Extract per-page text from every CQ TF PDF and build data/issues.json (issue metadata).

Text goes to text/<id>.txt with a '=== SÍÐA n ===' marker before each PDF page.
"""
import json, re, subprocess, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
man = json.load(open(ROOT / "data/manifest-archiver.json"))
pdfs = {p.name: p for p in (ROOT / "pdf").glob("*.pdf")}

def pdf_pages(p):
    out = subprocess.run(["pdfinfo", str(p)], capture_output=True, text=True).stdout
    m = re.search(r"^Pages:\s+(\d+)", out, re.M)
    return int(m.group(1)) if m else 0

issues = []
# issue number within a year can repeat across series? key = year-issue, check uniqueness
seen = {}
for it in man["issues"]:
    ser = "d" if "de IRA" in it["series"] else "c"
    iid = f"{it['year']}-{ser}{it['volume']}-{it['issue']:02d}"
    if iid in seen:
        raise SystemExit(f"duplicate id {iid}: {it['label']} / {seen[iid]}")
    seen[iid] = it["label"]
    pre = f"{it['year']}-{it['issue']:02d} – {it['series']}, {it['volume']}. árg., {it['issue']}. tbl"
    cand = [n for n in pdfs if n.startswith(pre)]
    if len(cand) != 1:
        raise SystemExit(f"no unique pdf for {iid}: {cand}")
    pdf = pdfs[cand[0]]
    n = pdf_pages(pdf)
    raw = subprocess.run(["pdftotext", "-enc", "UTF-8", str(pdf), "-"],
                         capture_output=True, text=True).stdout
    pages = raw.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    chars = [len(p.strip()) for p in pages]
    with open(ROOT / "text" / f"{iid}.txt", "w") as f:
        for i, p in enumerate(pages, 1):
            f.write(f"\n=== SÍÐA {i} ===\n")
            f.write(unicodedata.normalize("NFC", p).rstrip() + "\n")
    issues.append({
        "id": iid, "label": it["label"], "series": it["series"], "volume": it["volume"],
        "year": it["year"], "issue": it["issue"], "url": it["url"], "pdf_file": pdf.name,
        "pdf_pages": n, "text_chars": sum(chars),
        "empty_pages": [i + 1 for i, c in enumerate(chars) if c < 40],
    })

# keep entries from other sources (Útvarpstíðindi 1946–1947, see sources/utvarpstidindi/HEIMILD.md): they have no PDF here
old = json.load(open(ROOT / "data/issues.json")) if (ROOT / "data/issues.json").exists() else []
issues = [i for i in old if i.get("source")] + issues
json.dump(issues, open(ROOT / "data/issues.json", "w"), ensure_ascii=False, indent=1)
print(len(issues), "issues")
for i in issues:
    flag = f" EMPTY:{len(i['empty_pages'])}" if i["empty_pages"] else ""
    print(f"{i['id']} p={i['pdf_pages']:3d} chars={i['text_chars']:7d}{flag}")
