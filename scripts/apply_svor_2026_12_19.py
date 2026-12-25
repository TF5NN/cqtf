#!/usr/bin/env python3
"""One-off: apply the answers of 2026-12-19 (data/svor/2026-12-19.txt, AI research the user ran, not confirmed by ÍRA).

1. Records the answers in data/review.json (status leyst, svar, svarað, svar_frá) for points still open.
2. Fixes data/aliases.json (TF3G is Gísli G. Ófeigsson from 2009, not Einar Pálsson; new groups V-502, V-518, V-548–V-552).
3. Edits data/articles/*.json on the raw text (outside each file's "review" list).
Every edit must find its target, or the script stops before writing anything. Dry run unless --write.
"""
import json, re, sys
from pathlib import Path

A = Path(__file__).resolve().parent.parent / "data/articles"
D = lambda v: json.dumps(v, ensure_ascii=False)
raw, log = {}, []


def get(f):
    if f not in raw:
        raw[f] = (A / f"{f}.json").read_text()
    return raw[f]


def spans(f):
    """(start, end) of the editable text: everything except the review list."""
    t = get(f)
    m = re.search(r'"review":\s*\[', t)
    n = re.search(r'\n\s*"articles":', t)
    return [(0, m.start()), (n.start(), len(t))] if m else [(0, len(t))]


def sub(f, old, new, count=None, why=""):
    t, out, n, last = get(f), [], 0, 0
    for a, b in spans(f):
        seg = t[a:b]
        n += seg.count(old)
        out.append(t[last:a]); out.append(seg.replace(old, new)); last = b
    out.append(t[last:])
    if n == 0 or (count is not None and n != count):
        sys.exit(f"STOP {f}: {old[:80]!r} found {n} times (expected {count or '≥1'})")
    raw[f] = "".join(out)
    log.append(f"{f}: {old[:60]} → {new[:60]} ({n}×) {why}")


def art(f, title_start):
    d = json.loads(get(f))
    hits = [a for a in d["articles"] if a["title"].startswith(title_start)]
    if len(hits) != 1:
        sys.exit(f"STOP {f}: {len(hits)} articles titled {title_start!r}")
    return hits[0]


def calls(f, title, add=(), drop=(), ren=()):
    a = art(f, title)
    new = [dict(ren).get(c, c) for c in a["callsigns"] if c not in drop]
    new = list(dict.fromkeys(new + [c for c in add if c not in new]))
    sub(f, f'"callsigns": {D(a["callsigns"])}', f'"callsigns": {D(new)}', 1)


def note(f, title, extra):
    a = art(f, title)
    sub(f, f'"notes": {D(a["notes"])}', f'"notes": {D((a["notes"] or "").rstrip() + " " + extra)}', 1)


def val(files, old, new, why=""):
    for f in files:
        sub(f, D(old), D(new), why=why)



def asub(f, title, old, new, why=""):
    """Replace old once, inside one article only (from its title to the next title)."""
    a = art(f, title); t = get(f)
    i = t.index(f'"title": {D(a["title"])}'); j = t.find('"title": ', i + 10); j = len(t) if j < 0 else j
    if t[i:j].count(old) != 1:
        sys.exit(f"STOP {f} {title}: {old[:60]!r} found {t[i:j].count(old)} times")
    raw[f] = t[:i] + t[i:j].replace(old, new) + t[j:]
    log.append(f"{f}: {title[:30]}: {old[:50]} → {new[:50]} {why}")


def note(f, title, extra):
    a = art(f, title)
    asub(f, title, f'"notes": {D(a["notes"])}', f'"notes": {D(((a["notes"] or "").rstrip() + " " + extra).strip())}')


def calls(f, title, add=(), drop=(), ren=()):
    a = art(f, title)
    new = [dict(ren).get(c, c) for c in a["callsigns"] if c not in drop]
    new = list(dict.fromkeys(new + [c for c in add if c not in new]))
    asub(f, title, f'"callsigns": {D(a["callsigns"])}', f'"callsigns": {D(new)}')


def ment(f, title, name, call, why=""):
    """Add a person to an article's mentioned list (after the last entry)."""
    a = art(f, title)
    old = f'"mentioned": {D(a["mentioned"])}'
    if old in get(f):
        sub(f, old, f'"mentioned": {D(a["mentioned"] + [{"name": name, "callsign": call}])}', 1, why)
        return
    t = get(f); i = t.index(f'"title": {D(a["title"])}'); j = t.index('"mentioned": [', i)
    k = t.index("]", j)  # mentioned entries contain no brackets
    body = t[j + len('"mentioned": ['):k].rstrip()
    ind = re.search(r"\n(\s*)\{", t[j:k]).group(1) if "{" in body else "        "
    ins = ("," if body else "") + f"\n{ind}{D({'name': name, 'callsign': call})}"
    raw[f] = t[:j + len('"mentioned": [') + len(t[j + len('"mentioned": ['):k].rstrip())] + ins + t[j + len('"mentioned": [') + len(t[j + len('"mentioned": ['):k].rstrip()):]
    log.append(f"{f}: {title[:30]} + {name} {call} {why}")



def whole(f, old, new, why=""):
    """Replace every occurrence outside the review list (also free text)."""
    sub(f, old, new, why=why)


def opt(f, old, new, why=""):
    if old in get(f):
        sub(f, old, new, why=why)


def drop_line(f, frag, why=""):
    """Remove one officials line containing frag (whole line incl. newline)."""
    t = get(f); i = t.index(frag); a = t.rindex("\n", 0, i); b = t.index("\n", i)
    line = t[a:b]
    if not line.rstrip().endswith(","):
        sys.exit(f"STOP {f}: line not comma-terminated: {line[:80]}")
    raw[f] = t[:a] + t[b:]; log.append(f"{f}: - {frag[:70]} {why}")


def drop_ment(f, entry, why=""):
    t = get(f); n = len(re.findall(r",\s*" + re.escape(entry), t))
    if n != 1: sys.exit(f"STOP {f}: {entry} found {n}")
    raw[f] = re.sub(r",\s*" + re.escape(entry), "", t, count=1); log.append(f"{f}: - {entry} {why}")


def title_with(f, pred):
    hits = [a["title"] for a in json.loads(get(f))["articles"] if pred(a)]
    if len(hits) != 1: sys.exit(f"STOP {f}: {len(hits)} articles match")
    return hits[0]


def dedupe(f):
    d = json.loads(get(f))
    for a in d["articles"]:
        if len(set(a["callsigns"])) != len(a["callsigns"]):
            asub(f, a["title"], f'"callsigns": {D(a["callsigns"])}', f'"callsigns": {D(list(dict.fromkeys(a["callsigns"])))}', "dedupe")


R = A.parent.parent
S = "Samkvæmt AI-rannsókn 19.12.2026 (óstaðfest af ÍRA)"
FROM = "AI-rannsókn 19.12.2026 (óstaðfest af ÍRA)"


def articles():
    # --- V-163: unknown man on the 1976 Þjórsárdalur photo ---------------------------------------------
    ment("1998-c16-01", "Glæsilegur hópur", "Sveinn D.K. Lyngmó", "TF4DLN", "V-163")
    calls("1998-c16-01", "Glæsilegur hópur", add=["TF4DLN"])
    note("1998-c16-01", "Glæsilegur hópur", f"{S} (V-163): annar frá vinstri (standandi) er Sveinn D.K. Lyngmó, TF4DLN; sama mynd með nafnalýsingu í CQ TF 2023, 3. tbl., bls. 49.")
    # --- V-545/V-550: the 1935 card's TF3G is Einar Pálsson; TF3G from 2009 is Gísli G. Ófeigsson -------
    t = title_with("2009-c27-02", lambda a: {"name": "Einar Pálsson", "callsign": "TF3G"} in a["mentioned"])
    sub("2009-c27-02", '{"name": "Einar Pálsson", "callsign": "TF3G"}', '{"name": "Einar Pálsson", "callsign": "TF3EA"}', 1, "V-545/V-550")
    calls("2009-c27-02", t, add=["TF3EA"])
    note("2009-c27-02", t, f"{S} (V-545/V-550): TF3G á kortinu frá 1935 er Einar Pálsson (síðar TF3EA); kallmerkinu var úthlutað aftur 2009 til Gísla G. Ófeigssonar.")
    # --- V-495: TF3GS took over the repeaters; TF3GW (outgoing) only helped ------------------------------
    drop_line("2009-c27-03", '"callsign": "TF3GW", "role": "annað", "role_text": "umsjón endurvarpa", "year": 2009,', "V-495")
    # --- V-504/V-505: Award Manager terms -----------------------------------------------------------------
    sub("2009-c27-04.part1", '"callsign": "TF3AC", "role": "annað", "role_text": "Award Manager Í.R.A.", "year": 1984, "year_end": null,',
        '"callsign": "TF3AC", "role": "annað", "role_text": "Award Manager Í.R.A.", "year": 1980, "year_end": 1993,', 1, "V-504")
    sub("2009-c27-04.part1", '"callsign": "TF5B", "role": "annað", "role_text": "Award Manager Í.R.A.", "year": 1984, "year_end": 2009,',
        '"callsign": "TF5B", "role": "annað", "role_text": "Award Manager Í.R.A.", "year": 1994, "year_end": 2009,', 1, "V-505")
    # --- V-507, V-519: 2009-c27-04 part 2 -----------------------------------------------------------------
    val(["2009-c27-04.part2"], "TF3PB", "TF3DB", "V-519")
    t = title_with("2009-c27-04.part2", lambda a: {"name": "Billi", "callsign": None} in a["mentioned"])
    sub("2009-c27-04.part2", '{"name": "Billi", "callsign": null}', '{"name": "Brynjólfur Jónsson", "callsign": "TF5B"}', 1, "V-507")
    calls("2009-c27-04.part2", t, add=["TF5B"])
    for f in ["2009-c27-03", "2009-c27-04.part2"]:
        whole(f, '"name": "Guðlaugur Jónsson", "callsign": "TF8GX"', '"name": "Guðlaugur K. Jónsson", "callsign": "TF8GX"', "V-507")
    # --- V-513, V-514, V-515, V-520: 2010-c28-01 ------------------------------------------------------------
    whole("2010-c28-01.part1", "OH8NRC", "OH4NRC", "V-515")
    whole("2010-c28-01.part1", "Berger Lennart", "Lennart Berger", "V-514")
    sub("2010-c28-01.part1", '{"name": "Bjarni Sverrisson", "callsign": "TF3BG"}', '{"name": "Bjarni Sverrisson", "callsign": "TF3GB"}', 1, "V-520")
    calls("2010-c28-01.part1", title_with("2010-c28-01.part1", lambda a: "TF3BG" in a["callsigns"]), ren=[("TF3BG", "TF3GB")])
    sub("2010-c28-01.part1", '{"name": "G. Svanur Hjálmarsson", "callsign": null}', '{"name": "Gunnar Svanur Hjálmarsson", "callsign": null}', 1, "V-513")
    whole("2010-c28-01.part2", "Svanur Hilmarsson", "Svanur Hjálmarsson", "V-513")
    whole("2010-c28-01.part2", "TF3BG", "TF3GB", "V-520")
    # --- V-520, V-530, V-532: 2010-c28-02 -------------------------------------------------------------------
    t = title_with("2010-c28-02.part1", lambda a: "TF3BG" in a["callsigns"])
    sub("2010-c28-02.part1", '{"name": null, "callsign": "TF3BG"}', '{"name": "Bjarni Sverrisson", "callsign": "TF3GB"}', 1, "V-520")
    calls("2010-c28-02.part1", t, ren=[("TF3BG", "TF3GB")])
    whole("2010-c28-02.part1", "Berger Lennart", "Lennart Berger", "V-530")
    for f in ["2010-c28-02.part1", "2010-c28-02.part2"]:
        whole(f, "Matthías Hagvaag", "Mathías Hagvaag", "V-532")
    # --- V-539, V-543: 2010-c28-03 --------------------------------------------------------------------------
    sub("2010-c28-03", '"callsign": "TF3AS", "role": "heiðursfélagi", "role_text": "heiðursfélagi Í.R.A.", "year": 2009,',
        '"callsign": "TF3AS", "role": "heiðursfélagi", "role_text": "heiðursfélagi Í.R.A.", "year": 2005,', 1, "V-539")
    calls("2010-c28-03", title_with("2010-c28-03", lambda a: "TF3RPB" in a["callsigns"]), drop=["TF3RPB"])


def aliases():
    p = R / "data/aliases.json"; t = p.read_text()
    def rep(old, new):
        nonlocal t
        if t.count(old) != 1: sys.exit(f"STOP aliases: {old[:70]!r} found {t.count(old)} times")
        t = t.replace(old, new); log.append(f"aliases: {old[:60]} → {new[:60]}")
    rep('{"name": "Einar Pálsson", "calls": ["TF3EA", "TF3G"], "src": "V-479 (TF3G á QSL-korti 1935, „OLD 3EA“)"}',
        '{"name": "Einar Pálsson", "calls": ["TF3EA", {"call": "TF3G", "to": 1990}], "src": "V-479 (TF3G á QSL-korti 1935, „OLD 3EA“); V-545/V-550: TF3G frá 2009 er Gísli G. Ófeigsson"}')
    rep('{"name": "Gísli Ófeigsson", "calls": ["TF3US", "TF3USN", "TF3UST"], "src": "V-103"}',
        '{"name": "Gísli Ófeigsson", "calls": ["TF3US", "TF3USN", "TF3UST", {"call": "TF3G", "from": 2009}], "src": "V-103; V-550 (TF3G frá 2009)"}')
    rep('"src": "V-098, V-259 (TF3BG frá um 2009)"}', '"src": "V-098; V-520: TF3BG í CQ TF 2009–2012 er víxlprentvilla fyrir TF3GB (TF3BG var Bjarni Gíslason, d. 1981)"}')
    rep('{"name": "Ársæll Óskarsson", "calls": ["TF3AO", "TF3AOT"], "src": "V-187, V-214, V-217"}',
        '{"name": "Ársæll Óskarsson", "calls": ["TF3AO", "TF3AOT", {"call": "TF2AO", "from": 2001}], "src": "V-187, V-214, V-217; V-502 (TF2AO í Borgarfirði)"}')
    new = [
        '{"name": "Claudia Fava", "calls": ["K2LEO", "PA3LEO", "IZ1GLO"], "src": "V-518"}',
        '{"name": "Benedikt Sveinsson", "calls": ["TF3BNT", {"call": "TF3CY", "from": 2009}], "src": "V-548 (síðar TF3T; TF3T var áður Sveinn Guðmundsson, V-275)"}',
        '{"name": "Georg Kulp", "calls": [{"call": "TF3GZ", "from": 2010}, {"call": "TF3MSN", "from": 2006}], "src": "V-549 (TF3MSN var annar maður 1977)"}',
        '{"name": "Guðmundur Ingi Hjálmtýsson", "calls": ["TF3IGN", {"call": "TF3IG", "from": 2010}], "src": "V-551"}',
        '{"name": "Sigrún Gísladóttir", "calls": ["TF3YL", "TF1YL"], "src": "V-552"}',
    ]
    for g in new:
        if f'"name": "{json.loads(g)["name"]}"' in t: sys.exit(f"STOP aliases: {g[:40]} already there")
    rep('{"name": "Sigurður Finnbogason", "calls": ["TF3SF", "TF5C"], "src": "V-479 (TF5C á QSL-korti 1935)"}',
        '{"name": "Sigurður Finnbogason", "calls": ["TF3SF", "TF5C"], "src": "V-479 (TF5C á QSL-korti 1935)"},\n  ' + ",\n  ".join(new))
    t = t.replace('AI-rannsóknir 14., 15. og 17.12.2026', 'AI-rannsóknir 14., 15., 17. og 19.12.2026')
    json.loads(t)
    return p, t


def answers():
    txt = (R / "data/svor/2026-12-19.txt").read_text()
    ans, cur = {}, None
    for line in txt.splitlines():
        m = re.match(r"(V-\d{3})(?: \([^)]*\))?: (.*)", line)
        if m: cur = m.group(1); ans[cur] = m.group(2).strip(); continue
        if cur and line.strip() and not line.startswith("Ósvarað"): ans[cur] += " " + line.strip()
        if line.startswith("Ósvarað"): cur = None
    p = R / "data/review.json"; reg = json.load(open(p)); byid = {v["id"]: v for v in reg["items"].values()}
    done, skip = [], []
    for i, a in ans.items():
        v = byid.get(i)
        if not v: sys.exit(f"STOP review: {i} not in registry")
        if v["status"] != "opið": skip.append(i); continue
        v.update(status="leyst", svar=a, svarað="2026-12-19", svar_frá=FROM); done.append(i)
    log.append(f"review: {len(done)} resolved; already closed, left alone: {skip or 'none'}")
    return p, reg


articles()
ap, at = aliases()
rp, reg = answers()
for f in list(raw):
    dedupe(f)
for f, t in raw.items():
    json.loads(t)
print("\n".join(log))
print(f"{len(log)} edits, {len(raw)} article files" + ("" if "--write" in sys.argv else " (dry run, nothing written)"))
if "--write" in sys.argv:
    for f, t in raw.items():
        (A / f"{f}.json").write_text(t)
    ap.write_text(at)
    rp.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
