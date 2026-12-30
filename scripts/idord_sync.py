#!/usr/bin/env python3
"""Collect the `terms` lists from data/articles/*.json into the idord repository and commit + push them.

Writes ~/Work/idord/raw/cqtf/cqtf-ordfaeri.jsonl: one line per headword (grouped across all issues, accents
and case ignored), with every citation (issue, year, page, quote, link to the PDF on ira.is). Words from the
club's column in Útvarpstíðindi 1946–1947 (the precursor of CQ TF) are included too: their citations have
"pub": "Útvarpstíðindi", the printed page and a link to the page on Tímarit.is (CQ TF citations: "pub": "CQ TF"). idord.py loads it
with `import-cqtf` as the collection CQTF (see build.sh there).

Verdicts of the check pass (data/term_check.json, scripts/termcheck.py) are applied here: a settled word loses its flag,
gets the checked meaning first, and "checked" says on what basis. Words judged not to belong or still unknown stay flagged.

Run by scripts/nightly.py after each night (the user asked on 2026-12-17 that each night's progress be saved to
the repo). Commits only when the file changed.   Options:  --no-push   --no-commit
"""
import json, subprocess, sys, unicodedata
from collections import Counter
from datetime import datetime
from pathlib import Path

R = Path(__file__).resolve().parent.parent
IDORD = Path.home() / "Work/idord"
OUT = IDORD / "raw/cqtf/cqtf-ordfaeri.jsonl"
VERDICTS = R / "data/term_check.json"
AUTHOR = ["-c", "user.name=TF5NN", "-c", "user.email=TF5NN@users.noreply.github.com"]


def fold(s):
    s = " ".join(s.strip().lower().split())
    s = s.replace("ð", "d").replace("þ", "th").replace("æ", "ae").replace("ö", "o")
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def collect():
    issues = {i["id"]: i for i in json.load(open(R / "data/issues.json"))}
    groups, files = {}, 0
    for f in sorted((R / "data/articles").glob("*.json")):
        d = json.load(open(f))
        if d.get("terms") is None:
            continue
        files += 1
        meta = issues[d["issue"]]
        ut = meta.get("source") == "utvarpstidindi"
        arts = [a for a in d.get("articles", []) if a.get("printed_page_start") is not None]
        def printed(pg):   # page number printed in the magazine, from the article that covers this PDF page
            for a in arts:
                if a["pdf_page_start"] <= pg <= a["pdf_page_end"]:
                    return a["printed_page_start"] + pg - a["pdf_page_start"]
            return None
        for w in d["terms"]:
            g = groups.setdefault(fold(w["term"]), {"forms": Counter(), "kinds": Counter(), "variants": [],
                                                    "en": [], "meanings": [], "cites": [], "check": False, "flagged": {}})
            g["forms"][w["term"].strip()] += 1
            g["kinds"][w["kind"]] += 1
            for k in ("variants", "en"):
                for x in w[k]:
                    if x.strip() and x.strip().lower() not in (y.lower() for y in g[k]):
                        g[k].append(x.strip())
            g["check"] = g["check"] or bool(w.get("check"))
            if w.get("check"):
                g["flagged"].setdefault(f"{d['issue']} p{w['page']}", set()).add(w["meaning"].strip())
            if w["meaning"].strip() and w["meaning"].strip() not in g["meanings"]:
                g["meanings"].append(w["meaning"].strip())
            if ut:   # pages are printed page numbers; Tímarit.is page ids run on within a volume
                url = f"https://timarit.is/page/{meta['timarit_first'][1] + w['page'] - meta['timarit_first'][0]}"
            else:
                url = f"{meta['url']}#page={w['page']}"
            g["cites"].append({"issue": d["issue"], "year": meta["year"], "page": w["page"],
                               "printed_page": w["page"] if ut else printed(w["page"]), "label": meta["label"], "url": url,
                               "pub": "Útvarpstíðindi" if ut else "CQ TF", "quote": w["quote"].strip()})
    rows = []
    verdicts = json.load(open(VERDICTS)) if VERDICTS.exists() else {}
    for key, g in groups.items():
        term = g["forms"].most_common(1)[0][0]
        cites = sorted(g["cites"], key=lambda c: (c["year"], c["issue"], c["page"]))
        variants = [v for v in list(g["forms"]) + g["variants"] if v.lower() != term.lower()]
        rows.append({"id": key, "term": term, "kind": g["kinds"].most_common(1)[0][0],
                     "variants": list(dict.fromkeys(variants)), "en": g["en"], "meanings": g["meanings"],
                     "first_year": cites[0]["year"], "last_year": cites[-1]["year"],
                     "issues": len({c["issue"] for c in cites}), "check": g["check"], "citations": cites})
        if key in verdicts:
            apply_verdict(rows[-1], verdicts[key], g["flagged"])
    rows.sort(key=lambda r: r["id"])
    return rows, files


def apply_verdict(row, v, flagged):
    """Put one verdict of the check pass on a word. Flagged entries collected after the check keep the flag."""
    if v["verdict"] in ("staðfest", "leiðrétt"):
        row["check"] = not set(flagged) <= set(v["flagged"])
        doubtful = {m for where, ms in flagged.items() if where in v["flagged"] for m in ms}
        row["meanings"] = [v["meaning"]] + [m for m in row["meanings"] if m != v["meaning"] and m not in doubtful]
        row["en"] = v["en"] + [x for x in row["en"] if x.lower() not in (y.lower() for y in v["en"])]
        if v["term"] and v["term"] != row["term"]:
            row["variants"] = [row["term"]] + [x for x in row["variants"] if x != v["term"]]
            row["term"] = v["term"]
    row["checked"] = {"verdict": v["verdict"], "by": "AI, óstaðfest af ÍRA", "date": v["date"], "basis": v["basis"], "note": v["note"]}


def git(*a, check=True):
    return subprocess.run(["git", "-C", str(IDORD), *a], capture_output=True, text=True, check=check)


def main():
    args = sys.argv[1:]
    rows, files = collect()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    old = OUT.read_text() if OUT.exists() else None
    OUT.write_text(text)
    print(f"{len(rows)} terms from {files} files → {OUT}")
    if "--no-commit" in args:
        return
    if not git("status", "--porcelain", "--", str(OUT.relative_to(IDORD))).stdout.strip():
        print("idord: no change, nothing committed"); return
    git("add", str(OUT.relative_to(IDORD)))
    msg = (f"CQ TF orðfæri: {len(rows)} terms from {files} files ({datetime.now():%Y-%m-%d})\n\n"
           "Exported automatically by cqtf-index scripts/idord_sync.py after the nightly run.\n\n"
           "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n")
    git(*AUTHOR, "commit", "-q", "-m", msg, "--", str(OUT.relative_to(IDORD)))   # only this file
    print(f"idord: committed ({'new file' if old is None else 'updated'})")
    if "--no-push" in args:
        return
    pull = git(*AUTHOR, "pull", "-q", "--rebase", "--autostash", check=False)   # in case it was pushed from elsewhere
    if pull.returncode:
        print(f"idord: pull failed, not pushed: {pull.stderr.strip()[-400:]}"); sys.exit(1)
    p = git("push", "-q", "origin", "HEAD", check=False)
    print("idord: pushed" if p.returncode == 0 else f"idord: PUSH FAILED: {p.stderr.strip()[-400:]}")
    sys.exit(p.returncode)


if __name__ == "__main__":
    main()
