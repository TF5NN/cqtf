#!/usr/bin/env python3
"""Merge data/articles/*.json into site/data/cqtf.json (what the site loads) and write data/qa-report.md.

People: keyed by callsign when known; a name-only mention is linked to a callsign when that exact
name appears with exactly one callsign elsewhere; otherwise keyed by the folded name.
data/aliases.json lists people known under several callsigns (licence class N/T, another call area, a
foreign call); each group becomes one person, keyed by its first callsign (or, if that is not in the
data yet, its most used one).
Útvarpstíðindi 1946–1947 (series "Útvarpstíðindi", ids like 1946-u9-15): pages are the printed page numbers
(issue "page_range"), links go to Tímarit.is, and a name without a callsign is NOT linked to anyone by name
alone (1946 names collide with later holders of callsigns); data/aliases.json "names" lists the people known
to be the same.
"""
import collections, json, re, unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ISSUES = json.load(open(ROOT / "data/issues.json"))
BY_ID = {i["id"]: i for i in ISSUES}
OFFICE_ORDER = ["formaður", "varaformaður", "ritari", "gjaldkeri", "meðstjórnandi", "varamaður", "ritstjóri",
                "QSL-stjóri", "stöðvarstjóri", "VHF-stjóri", "prófnefnd", "endurskoðandi", "heiðursfélagi", "annað"]
SINGLE = {"formaður", "varaformaður", "ritari", "gjaldkeri"}   # one holder at a time (used in QA)
MAX_GAP = 4      # merge two years of the same office into one term if at most this far apart and no one
                 # else is recorded in that office in the years between
TYPE_ORDER = ["leiðari", "félagsstarf", "tækni", "keppnir", "dx", "viðtal", "saga", "minning",
              "reglur", "námskeið", "frásögn", "tilkynning", "annað"]


def fold(s):
    s = (s or "").lower().replace("þ", "th").replace("ð", "d").replace("æ", "ae").replace("ö", "o")
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def load_issue_files():
    """issue id -> (issue_meta, [articles]) ; parts merged and deduplicated by start page + title."""
    files = collections.defaultdict(list)
    for f in sorted((ROOT / "data/articles").glob("*.json")):
        d = json.load(open(f))
        files[d["issue"]].append(d)
    out, problems = {}, []
    for iid, parts in files.items():
        parts.sort(key=lambda d: d["pages"][0])
        meta = next((p.get("issue_meta") for p in parts if p.get("issue_meta")), None)
        offs = [o for p in parts for o in (p.get("officials") or [])]
        lo, hi = BY_ID[iid].get("page_range") or [1, BY_ID[iid]["pdf_pages"]]
        covered = sum(p["pages"][1] - p["pages"][0] + 1 for p in parts)
        if covered != hi - lo + 1 or parts[0]["pages"][0] != lo:
            problems.append(f"{iid}: parts cover {covered} of {hi - lo + 1} pages "
                            f"({[p['pages'] for p in parts]})")
        arts, seen = [], set()
        for p in parts:
            for a in p["articles"]:
                k = (a["pdf_page_start"], fold(a["title"]))
                if k in seen:
                    problems.append(f"{iid}: duplicate article removed: p.{k[0]} {a['title']!r}")
                    continue
                seen.add(k)
                arts.append(a)
        arts.sort(key=lambda a: a["pdf_page_start"])
        out[iid] = (meta, arts, offs)
    return out, problems


def load_aliases(data):
    """callsign -> [(from_year, to_year, canonical callsign)] from data/aliases.json."""
    f = ROOT / "data/aliases.json"
    if not f.exists():
        return {}
    used = collections.Counter()
    for iid, (meta, arts, offs) in data.items():
        for p in [p for a in arts for p in a["authors"] + a["mentioned"]] + offs:
            if p.get("callsign"):
                used[p["callsign"]] += 1
    out = {}
    for g in json.load(open(f))["people"]:
        calls = [c if isinstance(c, dict) else {"call": c} for c in g["calls"]]
        first = calls[0]["call"]       # the main callsign, listed first; else the most used one
        canon = first if used[first] else max(calls, key=lambda c: (used[c["call"]], -calls.index(c)))["call"]
        for c in calls:
            out.setdefault(c["call"], []).append((c.get("from", 0), c.get("to", 9999), canon))
    return out


def load_name_links():
    """folded name -> person key, for name-only people in Útvarpstíðindi (data/aliases.json "names")."""
    f = ROOT / "data/aliases.json"
    return {fold(n["name"]): n["key"] for n in json.load(open(f)).get("names", [])} if f.exists() else {}


def main():
    data, problems = load_issue_files()
    aliases = load_aliases(data)
    name_links = load_name_links()

    def canon(call, year):
        for a, b, c in aliases.get(call, []):
            if a <= year <= b:
                return c
        return call

    # --- people -------------------------------------------------------------------------------
    pairs = collections.defaultdict(collections.Counter)   # folded name -> Counter(callsign)
    for iid, (meta, arts, offs) in data.items():
        for p in [p for a in arts for p in a["authors"] + a["mentioned"]] + offs:
            if p.get("name") and p.get("callsign"):
                pairs[fold(p["name"])][canon(p["callsign"], BY_ID[iid]["year"])] += 1

    def person_key(p, year, iid=None):
        if p.get("callsign"):
            return canon(p["callsign"], year)
        if iid and BY_ID[iid]["series"] == "Útvarpstíðindi":
            return name_links.get(fold(p["name"])) or "n:" + fold(p["name"]) + " (útv.)"
        c = pairs.get(fold(p["name"]))
        if c and len(c) == 1:
            return next(iter(c))
        return "n:" + fold(p["name"])

    people = {}

    def touch(p, role, idx, year, iid=None):
        k = person_key(p, year, iid)
        e = people.setdefault(k, {"k": k, "names": collections.Counter(), "a": [], "m": [], "calls": collections.Counter()})
        if p.get("callsign"):
            e["calls"][p["callsign"]] += 1
        if p.get("name"):
            e["names"][p["name"].strip()] += 1
        if role is None:
            return k
        lst = e["a"] if role == "a" else e["m"]
        if not lst or lst[-1] != idx:
            lst.append(idx)
        return k

    # --- articles + issues --------------------------------------------------------------------
    articles, issues_out = [], []
    for iss in ISSUES:
        iid = iss["id"]
        meta, arts, _ = data.get(iid, (None, [], []))
        first = len(articles)
        for n, a in enumerate(arts):
            idx = len(articles)
            akeys = [touch(p, "a", idx, iss["year"], iid) for p in a["authors"]]
            mkeys = [touch(p, "m", idx, iss["year"], iid) for p in a["mentioned"] if person_key(p, iss["year"], iid) not in akeys]
            articles.append({
                "i": iid, "t": a["title"], "ti": 1 if a["title_inferred"] else 0, "y": a["type"],
                "s": a["summary"],
                "a": [[p.get("name"), p.get("callsign"), p.get("role", "höfundur"), k]
                      for p, k in zip(a["authors"], akeys)],
                "m": mkeys,
                "c": a["callsigns"], "g": a["tags"],
                "p": [a["pdf_page_start"], a["pdf_page_end"]], "pp": a["printed_page_start"],
                "cf": a["confidence"][0],
            })
        row = {
            "id": iid, "label": iss["label"], "series": iss["series"], "vol": iss["volume"],
            "year": iss["year"], "no": iss["issue"], "url": iss["url"], "pages": iss["pdf_pages"],
            "month": (meta or {}).get("month"), "date": (meta or {}).get("date_text"),
            "editors": (meta or {}).get("editors") or [],
            "arts": [first, len(articles)], "done": iid in data,
        }
        if iss.get("source") == "utvarpstidindi":   # not CQ TF: the site labels it and links to Tímarit.is
            row.update(src="ut", pages=len(iss["ira_pages"]), tp=iss["timarit_first"], pl=iss["ira_pages"],
                       prov=iss["provenance"])
        issues_out.append(row)

    # --- officials ----------------------------------------------------------------------------
    off_rows = []   # (key, role, role_text, year, name, callsign, issue, page, source)
    for iss in ISSUES:
        if iss["id"] not in data:
            continue
        for o in data[iss["id"]][2]:
            k = touch(o, None, None, o["year"], iss["id"])
            for y in range(o["year"], (o["year_end"] or o["year"]) + 1):
                off_rows.append((k, o["role"], o["role_text"].strip(), y, o.get("name"), o.get("callsign"),
                                 iss["id"], o["page"], o["source"]))
    office_id = lambda role, text: role if role != "annað" else "annað:" + fold(text)
    holders = collections.defaultdict(set)         # (office, year) -> keys
    for k, role, text, y, *_ in off_rows:
        holders[(office_id(role, text), y)].add(k)
    terms = collections.defaultdict(lambda: collections.defaultdict(list))   # key -> office -> rows
    for r in off_rows:
        terms[r[0]][office_id(r[1], r[2])].append(r)
    off_people, off_json_people = {}, {}
    for k, offices in terms.items():
        lst = []
        for oid, rows in offices.items():
            years = sorted({r[3] for r in rows})
            ranges = [[years[0], years[0]]]
            for y in years[1:]:
                last = ranges[-1][1]
                between = range(last + 1, y)
                if y - last <= MAX_GAP and not any(holders.get((oid, b), set()) - {k} for b in between):
                    ranges[-1][1] = y
                else:
                    ranges.append([y, y])
            role = rows[0][1]
            text = collections.Counter(r[2] for r in rows).most_common(1)[0][0]
            for a, b in ranges:
                src = sorted({(r[6], r[7], r[8]) for r in rows if a <= r[3] <= b})
                lst.append({"role": role, "role_text": text, "from": a, "to": b,
                            "sources": [{"issue": i, "page": pg, "source": so} for i, pg, so in src]})
        lst.sort(key=lambda t: (t["from"], OFFICE_ORDER.index(t["role"])))
        off_people[k] = [[t["role"], t["role_text"] if t["role"] == "annað" else None, t["from"], t["to"]] for t in lst]
        off_json_people[k] = lst
    boards = collections.defaultdict(list)
    for (oid, y), keys in holders.items():
        for k in keys:
            role = oid.split(":")[0]
            text = next(r[2] for r in off_rows if r[0] == k and r[3] == y and office_id(r[1], r[2]) == oid)
            boards[y].append([role, text if role == "annað" else None, k])
    for y in boards:
        boards[y].sort(key=lambda b: (OFFICE_ORDER.index(b[0]), b[1] or "", b[2]))
    bsrc = collections.defaultdict(set)            # year -> series the year's officials come from
    for r in off_rows:
        bsrc[r[3]].add("Útvarpstíðindi" if BY_ID[r[6]]["series"] == "Útvarpstíðindi" else "CQ TF")
    bsrc = {str(y): sorted(v, key=lambda x: x != "Útvarpstíðindi") for y, v in bsrc.items() if "Útvarpstíðindi" in v}

    people_out = {}
    for k, e in people.items():
        names = [n for n, _ in e["names"].most_common()]
        people_out[k] = {"n": names, "c": k if not k.startswith("n:") else None, "a": e["a"], "m": e["m"]}
        other = [c for c, _ in e["calls"].most_common() if c != k]
        if other:
            people_out[k]["cc"] = other      # other callsigns of the same person (data/aliases.json)

    out = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
           "types": TYPE_ORDER, "issues": issues_out, "articles": articles, "people": people_out,
           "offices": OFFICE_ORDER, "off": off_people, "boards": {str(y): boards[y] for y in sorted(boards)},
           "bsrc": bsrc}
    (ROOT / "site/data").mkdir(parents=True, exist_ok=True)
    with open(ROOT / "site/data/cqtf.json", "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

    with open(ROOT / "data/officials.json", "w") as f:
        json.dump({"generated": out["generated"],
                   "note": "ÍRA officials as recorded in CQ TF and, for 1946–1947, in the club's column in Útvarpstíðindi "
                           "(built by scripts/build.py from data/articles/*.json; sources list the issue ids)",
                   "by_year": {str(y): [{"role": r, "role_text": t, "key": k, "name": (people_out[k]["n"] or [None])[0],
                                         "callsign": people_out[k]["c"]} for r, t, k in boards[y]] for y in sorted(boards)},
                   "by_person": {k: {"names": people_out[k]["n"], "callsign": people_out[k]["c"], "terms": v}
                                 for k, v in sorted(off_json_people.items())}},
                  f, ensure_ascii=False, indent=1)

    # --- QA report ----------------------------------------------------------------------------
    L = [f"# QA report – CQ TF index", "", f"Generated {out['generated']}", "",
         f"- Issues done: {len(data)} / {len(ISSUES)}",
         f"- Articles: {len(articles)}",
         f"- People: {len(people_out)} ({sum(1 for p in people_out.values() if p['c'])} with a callsign)", ""]
    missing = [i["id"] for i in ISSUES if i["id"] not in data]
    if missing:
        L += ["## Issues not yet indexed", "", ", ".join(missing), ""]
    if problems:
        L += ["## Merge problems", ""] + [f"- {p}" for p in problems] + [""]
    multi = [(k, p["n"]) for k, p in people_out.items() if p["c"] and len({fold(n).split(" ")[0] for n in p["n"]}) > 1]
    if multi:
        L += ["## Callsigns with more than one first name (reissued callsign or error?)", ""]
        L += [f"- {k}: {' / '.join(n)}" for k, n in sorted(multi)] + [""]
    amb = [(n, dict(c)) for n, c in pairs.items() if len(c) > 1]
    if amb:
        L += ["## Names that appear with more than one callsign", ""]
        L += [f"- {n}: {c}" for n, c in sorted(amb)] + [""]
    clash = [(y, r, [people_out[k]["n"][0] if people_out[k]["n"] else k for rr, t, k in boards[y] if rr == r])
             for y in sorted(boards) for r in SINGLE]
    clash = [c for c in clash if len(c[2]) > 1]
    if clash:
        L += ["## Offices with more than one holder in the same year (change of officer, or error?)", ""]
        L += [f"- {y} {r}: {' / '.join(n)}" for y, r, n in clash] + [""]
    low = [a for a in articles if a["cf"] != "h"]
    raw = {(iid, a["pdf_page_start"], a["title"]): a for iid, (m, arts, _) in data.items() for a in arts}
    if low:
        L += ["## Medium/low-confidence articles", ""]
        for a in low:
            r = raw.get((a["i"], a["p"][0], a["t"]), {})
            L.append(f"- {a['i']} p.{a['p'][0]} [{a['cf']}] {a['t']}: {r.get('notes', '')}")
        L.append("")
    tags = collections.Counter(g for a in articles for g in a["g"])
    L += ["## Most common tags", "", ", ".join(f"{t} ({n})" for t, n in tags.most_common(80)), ""]
    (ROOT / "data/qa-report.md").write_text("\n".join(L))
    size = (ROOT / "site/data/cqtf.json").stat().st_size
    print(f"{len(data)} issues, {len(articles)} articles, {len(people_out)} people, "
          f"{sum(len(v) for v in off_people.values())} official terms, cqtf.json {size/1024:.0f} KB")


if __name__ == "__main__":
    main()
