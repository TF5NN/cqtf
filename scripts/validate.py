#!/usr/bin/env python3
"""Validate one or more data/articles/*.json files against AGENT_BRIEF.md. Prints OK or the problems found."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ISSUES = {i["id"]: i for i in json.load(open(ROOT / "data/issues.json"))}
TYPES = {"leiðari", "félagsstarf", "tækni", "keppnir", "dx", "viðtal", "saga", "minning",
         "reglur", "námskeið", "frásögn", "tilkynning", "annað"}
ROLES = {"höfundur", "þýðandi", "ljósmyndir", "samantekt"}
OFFICES = {"formaður", "varaformaður", "ritari", "gjaldkeri", "meðstjórnandi", "varamaður", "ritstjóri",
           "QSL-stjóri", "stöðvarstjóri", "VHF-stjóri", "prófnefnd", "endurskoðandi", "heiðursfélagi", "annað"}
OFF_KEYS = {"name", "callsign", "role", "role_text", "year", "year_end", "source", "page"}
TERM_KEYS = {"term", "variants", "en", "kind", "meaning", "quote", "page", "check"}
TERM_KINDS = {"tækniorð", "slangur", "tökuorð", "skammstöfun", "stofnun", "annað"}
REVIEW_KINDS ={"ólæsilegt", "ósamræmi", "óvíst", "leiðrétt", "annað"}
CALL_RE = re.compile(r"^[A-Z0-9]{1,3}[0-9][A-Z0-9]*[A-Z]$|^[A-Z]{1,2}[0-9]{1,4}[A-Z]{0,4}$")
ART_KEYS = {"title", "title_inferred", "type", "summary", "authors", "mentioned", "callsigns", "tags",
            "pdf_page_start", "pdf_page_end", "printed_page_start", "confidence", "notes"}


def check(path):
    errs, warns = [], []
    try:
        d = json.load(open(path))
    except Exception as e:
        return [f"invalid JSON: {e}"], []
    iid = d.get("issue")
    if iid not in ISSUES:
        return [f"unknown issue id {iid!r}"], []
    meta = ISSUES[iid]
    name = Path(path).name
    if not (name == f"{iid}.json" or re.fullmatch(re.escape(iid) + r"\.part\d+\.json", name)):
        errs.append(f"file name {name} does not match issue {iid}")
    lo, hi = meta.get("page_range") or [1, meta["pdf_pages"]]   # page_range: sources numbered by printed page (Útvarpstíðindi)
    pages = d.get("pages")
    if not (isinstance(pages, list) and len(pages) == 2 and lo <= pages[0] <= pages[1] <= hi):
        errs.append(f"pages must be [first, last] within {lo}..{hi}")
        pages = [lo, hi]
    im = d.get("issue_meta")
    if pages[0] == lo:
        if not isinstance(im, dict):
            errs.append("issue_meta missing (the file contains page 1)")
        else:
            for k in ("date_text", "month", "editors", "note"):
                if k not in im:
                    errs.append(f"issue_meta.{k} missing")
            if im.get("month") is not None and im.get("month") not in range(1, 13):
                errs.append("issue_meta.month must be 1-12 or null")
            for p in im.get("editors") or []:
                errs += [f"issue_meta.editors: {e}" for e in check_person(p, False)]
    offs = d.get("officials")
    if not isinstance(offs, list):
        errs.append("officials missing (a list, [] if your pages name no club officials)")
        offs = []
    for n, o in enumerate(offs, 1):
        t = f"officials {n}"
        if not isinstance(o, dict) or set(o) != OFF_KEYS:
            errs.append(f"{t}: fields must be exactly {sorted(OFF_KEYS)}"); continue
        errs += [f"{t}: {e}" for e in check_person({"name": o["name"], "callsign": o["callsign"]}, False)]
        if o["role"] not in OFFICES:
            errs.append(f"{t}: role {o['role']!r} must be one of {sorted(OFFICES)}")
        if not isinstance(o["role_text"], str) or not o["role_text"].strip():
            errs.append(f"{t}: role_text must be text")
        y, ye = o["year"], o["year_end"]
        if not (isinstance(y, int) and 1930 <= y <= 2030):
            errs.append(f"{t}: year must be a year (1930-2030)")
        elif ye is not None and not (isinstance(ye, int) and y <= ye <= 2030):
            errs.append(f"{t}: year_end must be null or a year >= year")
        if o["source"] not in ("haus", "aðalfundur", "grein"):
            errs.append(f"{t}: source must be haus, aðalfundur or grein")
        if not (isinstance(o["page"], int) and pages[0] <= o["page"] <= pages[1]):
            errs.append(f"{t}: page must be a PDF page in your range {pages}")
    rev = d.get("review")
    if not isinstance(rev, list):
        errs.append("review missing (a list of points for a human to check, [] if none)")
        rev = []
    for n, r in enumerate(rev, 1):
        t = f"review {n}"
        if not isinstance(r, dict) or set(r) != {"page", "kind", "text"}:
            errs.append(f"{t}: fields must be exactly ['kind', 'page', 'text']"); continue
        if r["kind"] not in REVIEW_KINDS:
            errs.append(f"{t}: kind {r['kind']!r} must be one of {sorted(REVIEW_KINDS)}")
        if r["page"] is not None and not (isinstance(r["page"], int) and pages[0] <= r["page"] <= pages[1]):
            errs.append(f"{t}: page must be null or a PDF page in your range {pages}")
        if not isinstance(r["text"], str) or len(r["text"].strip()) < 15:
            errs.append(f"{t}: text must say what to check (in Icelandic)")
    terms = d.get("terms")
    if terms is None:   # warning only: files written before 2026-12-17 get it in the backfill
        warns.append("terms missing (a list of vocabulary entries, [] if none; see 'Vocabulary' in the brief)")
        terms = []
    elif not isinstance(terms, list):
        errs.append("terms must be a list")
        terms = []
    seen = set()
    for n, w in enumerate(terms, 1):
        t = f"terms {n}"
        if not isinstance(w, dict) or set(w) != TERM_KEYS:
            errs.append(f"{t}: fields must be exactly {sorted(TERM_KEYS)}"); continue
        t = f"terms {n} ({str(w['term'])[:25]!r})"
        if not isinstance(w["term"], str) or not w["term"].strip() or len(w["term"]) > 60:
            errs.append(f"{t}: term must be a word or short expression")
        elif w["term"].strip().lower() in seen:
            errs.append(f"{t}: listed twice in this file")
        else:
            seen.add(w["term"].strip().lower())
        for k in ("variants", "en"):
            if not isinstance(w[k], list) or not all(isinstance(x, str) and x.strip() for x in w[k]):
                errs.append(f"{t}: {k} must be a list of strings ([] if none)")
        if w["kind"] not in TERM_KINDS:
            errs.append(f"{t}: kind {w['kind']!r} must be one of {sorted(TERM_KINDS)}")
        if not isinstance(w["check"], bool):
            errs.append(f"{t}: check must be true/false")
        if not isinstance(w["meaning"], str) or len(w["meaning"].strip()) > 300 or 0 < len(w["meaning"].strip()) < 10:
            errs.append(f"{t}: meaning must be a short sentence (10-300 characters) or \"\"")
        elif not w["meaning"].strip() and w["check"] is not True:
            errs.append(f"{t}: meaning is empty, so check must be true")
        if not isinstance(w["quote"], str) or not (3 <= len(w["quote"].strip()) <= 300):
            errs.append(f"{t}: quote must be text of 3-300 characters")
        if not (isinstance(w["page"], int) and pages[0] <= w["page"] <= pages[1]):
            errs.append(f"{t}: page must be a PDF page in your range {pages}")
    arts = d.get("articles")
    if not isinstance(arts, list) or not arts:
        errs.append("articles missing or empty")
        arts = []
    prev = 0
    for n, a in enumerate(arts, 1):
        t = f"article {n} ({str(a.get('title'))[:30]!r})"
        miss = ART_KEYS - set(a)
        extra = set(a) - ART_KEYS
        if miss:
            errs.append(f"{t}: missing {sorted(miss)}")
            continue
        if extra:
            errs.append(f"{t}: unknown fields {sorted(extra)}")
        if not isinstance(a["title"], str) or not a["title"].strip():
            errs.append(f"{t}: empty title")
        elif a["title"].isupper() and len(a["title"]) > 12:
            warns.append(f"{t}: title in all caps, fix the case")
        if not isinstance(a["title_inferred"], bool):
            errs.append(f"{t}: title_inferred must be true/false")
        if a["type"] not in TYPES:
            errs.append(f"{t}: type {a['type']!r} is not allowed")
        s = a["summary"]
        if not isinstance(s, str) or len(s) < 30:
            errs.append(f"{t}: summary missing or too short")
        elif len(s) > 450:
            errs.append(f"{t}: summary too long ({len(s)} chars, max ~350)")
        for p in a["authors"]:
            errs += [f"{t}: authors: {e}" for e in check_person(p, True)]
        for p in a["mentioned"]:
            errs += [f"{t}: mentioned: {e}" for e in check_person(p, False)]
        if not isinstance(a["callsigns"], list):
            errs.append(f"{t}: callsigns must be a list")
        else:
            for c in a["callsigns"]:
                if not isinstance(c, str) or c != c.upper() or " " in c:
                    errs.append(f"{t}: callsign {c!r} must be uppercase with no spaces")
            if len(set(a["callsigns"])) != len(a["callsigns"]):
                errs.append(f"{t}: duplicate callsigns")
            people_calls = {p.get("callsign") for p in a["authors"] + a["mentioned"] if p.get("callsign")}
            missing = people_calls - set(a["callsigns"])
            if missing:
                errs.append(f"{t}: callsigns of people missing from callsigns: {sorted(missing)}")
        if not isinstance(a["tags"], list) or not (1 <= len(a["tags"]) <= 10):
            errs.append(f"{t}: tags must be a list of 2-8 items")
        ps, pe = a["pdf_page_start"], a["pdf_page_end"]
        if not (isinstance(ps, int) and isinstance(pe, int) and lo <= ps <= pe <= hi):
            errs.append(f"{t}: invalid pdf_page_start/end ({ps}, {pe})")
        else:
            if not (pages[0] <= ps <= pages[1]):
                errs.append(f"{t}: pdf_page_start {ps} is outside your range {pages}")
            if ps < prev:
                errs.append(f"{t}: articles not in page order")
            prev = ps
        pp = a["printed_page_start"]
        if pp is not None and not (isinstance(pp, int) and 0 <= pp <= 500):
            errs.append(f"{t}: printed_page_start must be an integer or null")
        if a["confidence"] not in ("high", "medium", "low"):
            errs.append(f"{t}: confidence must be high/medium/low")
        if not isinstance(a["notes"], str):
            errs.append(f"{t}: notes must be a string")
    return errs, warns


def check_person(p, author):
    e = []
    if not isinstance(p, dict):
        return ["must be an object {name, callsign}"]
    keys = {"name", "callsign"} | ({"role"} if author else set())
    if set(p) != keys:
        e.append(f"{p}: fields must be exactly {sorted(keys)}")
    n, c = p.get("name"), p.get("callsign")
    if not n and not c:
        e.append(f"{p}: needs a name or a callsign")
    if n is not None and (not isinstance(n, str) or not n.strip()):
        e.append(f"{p}: name must be text or null")
    if c is not None:
        if not isinstance(c, str) or c != c.upper() or "/" in c or " " in c:
            e.append(f"{p}: callsign must be uppercase, with no / or spaces")
        elif not CALL_RE.match(c):
            e.append(f"{p}: callsign {c!r} does not look like a callsign")
    if author and p.get("role") not in ROLES:
        e.append(f"{p}: role must be one of {sorted(ROLES)}")
    return e


if __name__ == "__main__":
    bad = 0
    for f in sys.argv[1:]:
        errs, warns = check(f)
        for w in warns:
            print(f"{f}: warning: {w}")
        if errs:
            bad += 1
            for e in errs:
                print(f"{f}: ERROR: {e}")
        else:
            print(f"{f}: OK")
    sys.exit(1 if bad else 0)
