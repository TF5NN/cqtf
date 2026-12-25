#!/usr/bin/env python3
"""One-off: apply the answers of 2026-12-17 (data/svor/2026-12-17.txt, AI research, not confirmed by ÍRA) to data/articles/*.json.

Edits are made on the raw text (outside each file's "review" list) so the files keep their layout.
Every edit must find its target, or the script stops before writing anything.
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


S = "Samkvæmt AI-rannsókn 17.12.2026 (óstaðfest af ÍRA)"


def pass1():
    S0 = "Samkvæmt AI-rannsókn 17.12.2026 (óstaðfest af ÍRA)"
    # --- spelling across all files ----------------------------------------------------------------------
    for p in sorted(A.glob("*.json")):
        f, disk = p.stem, p.read_text()
        for v in ["Matthías Hagvaag", "Mattías Hagvaag", "Matthias Hagvaag"]:
            if D(v) in disk: val([f], v, "Mathías Hagvaag", "V-277/V-286/V-306")
        if D("Ingimundur Björgvinson") in disk: val([f], "Ingimundur Björgvinson", "Ingimundur Björgvinsson", "V-330/V-422")

    # --- callsign typos -----------------------------------------------------------------------------------
    whole("1998-c16-02", "VE3NJK", "VE6NJK", "V-269")
    val(["2000-c18-01"], "TF3OF", "TF3OM", "V-228/V-265"); val(["2000-c18-01"], "ZL4RK", "ZL3RK", "V-227")
    val(["2000-c18-01"], "Gústaf Arnar", "Gústav Arnar", "V-225")
    val(["2001-c19-01"], "TF3GX", "TF8GX", "V-245")
    sub("2001-c19-01", '{"name": null, "callsign": "TF8GX", "role": "höfundur"}', '{"name": "Guðlaugur K. Jónsson", "callsign": "TF8GX", "role": "höfundur"}', 1, "V-245")
    sub("2001-c19-01", '{"name": "Jim", "callsign": "VA3JQ"}', '{"name": "John", "callsign": "VA3JQ"}', 1, "V-246")
    val(["2001-c19-01"], "TF5S", "TF5SJ", "V-270")
    drop_ment("2001-c19-03", '{"name": null, "callsign": "TF3BG"}', "V-259")
    calls("2001-c19-03", title_with("2001-c19-03", lambda a: "TF3BG" in a["callsigns"]), drop=["TF3BG"])
    val(["2001-c19-04"], "TF3NK", "TF3NJ", "V-300")
    whole("2001-c19-04", '"name": "Sveinn Guðmundsson", "callsign": null', '"name": "Sveinn Guðmundsson", "callsign": "TF3T"', "V-275")
    val(["2001-c19-05"], "9A1A", "5A1A", "V-279")
    val(["2003-c21-01"], "TF3B", "TF3BB", "V-297"); val(["2003-c21-01"], "TF3VD", "TF3VG", "V-298")
    sub("2003-c21-01", '{"name": "Valtýr", "callsign": "TF3VG"}', '{"name": "Valtýr Einarsson", "callsign": "TF3VG"}', 1, "V-298")
    val(["2003-c21-02"], "TF3SJ", "TF5SJ", "V-307"); val(["2003-c21-03"], "4W6DX", "4W3DX", "V-313")
    val(["2003-c21-05"], "TF3ES", "TF3AS", "V-354"); val(["2004-c22-05"], "LX6EG", "LX9EG", "V-341")
    val(["2005-c23-02"], "TF3RON", "TF8RON", "V-403")
    val(["2006-c24-02"], "PB2P", "PB2T", "V-376"); whole("2006-c24-02", "PB2P", "PB2T", "V-376")
    val(["2006-c24-03"], "TF3SSN", "TF3SNN", "V-383"); val(["2007-c25-03"], "TF3SSN", "TF3SNN", "V-438")
    val(["2006-c24-04"], "TF3ING", "TF3IGN", "V-387")
    sub("2006-c24-04", '{"name": null, "callsign": "TF3IGN"}', '{"name": "Guðmundur Ingi Hjálmtýsson", "callsign": "TF3IGN"}', why="V-387")
    drop_ment("2006-c24-04", '{"name": "Guðmundur", "callsign": null}', "V-387")
    val(["2008-c26-04"], "TF3BM", "TF3GB", "V-456"); val(["2008-c26-04"], "TF3BW", "TF5BW", "V-457"); val(["2008-c26-04"], "TF3MLN", "TF3LMN", "V-486")
    sub("2008-c26-04", '{"name": null, "callsign": "TF3GB", "role": "QSL-stjóri"', '{"name": "Bjarni Sverrisson", "callsign": "TF3GB", "role": "QSL-stjóri"', 1, "V-456")
    opt("2008-c26-04", '{"name": null, "callsign": "TF3GB"}', '{"name": "Bjarni Sverrisson", "callsign": "TF3GB"}', "V-456")
    opt("2008-c26-04", '{"name": null, "callsign": "TF5BW"}', '{"name": "Brynjólfur Jónsson", "callsign": "TF5BW"}', "V-457")
    val(["2009-c27-01"], "TF2WCL", "TF2WLC", "V-468")

    # --- names --------------------------------------------------------------------------------------------
    whole("1999-c17-05", '"name": "Kristján", "callsign": "TF3KB"', '"name": "Kristján Benediktsson", "callsign": "TF3KB"', "V-223")
    whole("2000-c18-04", '"name": "Sæli", "callsign": "TF3AO"', '"name": "Ársæll Óskarsson", "callsign": "TF3AO"', "V-239")
    whole("2000-c18-04", "Martti Lane", "Martti Laine", "V-240")
    whole("2000-c18-04", '{"name": "Ole Garpested", "callsign": null}', '{"name": "Ole Garpestad", "callsign": "LA2RR"}', "V-242")
    t = title_with("2000-c18-05", lambda a: {"name": "Smári", "callsign": None} in a["mentioned"])
    sub("2000-c18-05", '{"name": "Smári", "callsign": null}', '{"name": "Sigurður Smári Hreinsson", "callsign": "TF8SM"}', 1, "V-244")
    calls("2000-c18-05", t, add=["TF8SM"])
    whole("2001-c19-03", '"name": null, "callsign": "TF3TXT"', '"name": "Heimir S. Jónsson", "callsign": "TF3TXT"', "V-257")
    sub("2001-c19-03", '{"name": null, "callsign": "TF3FHT"}', '{"name": "Málfríður Haraldsdóttir", "callsign": "TF3FHT"}', 1, "V-258")
    opt("2001-c19-05", '{"name": null, "callsign": "DL8DXL"}', '{"name": "Manfred Grimm", "callsign": "DL8DXL"}', "V-280")
    opt("2002-c20-01", '{"name": null, "callsign": "TF3A"}', '{"name": "Haraldur Sigurðsson", "callsign": "TF3A"}', "V-284")
    sub("2002-c20-02", '{"name": null, "callsign": "TF3WO"}', '{"name": "Guðjón H. Egilsson", "callsign": "TF3WO"}', 1, "V-287")
    opt("2002-c20-03", '"name": null, "callsign": "TF3KB"', '"name": "Kristján Benediktsson", "callsign": "TF3KB"', "V-289")
    for f in ["2004-c22-01", "2006-c24-01", "2006-c24-02"]:
        sub(f, '{"name": null, "callsign": "LA0BX", "role": "höfundur"}', '{"name": "Sigfús Jónsson", "callsign": "LA0BX", "role": "höfundur"}', 1, "V-326/V-374/V-381")
    sub("2006-c24-02", '{"name": "Sigurður", "callsign": "TF3CW"}', '{"name": "Sigurður R. Jakobsson", "callsign": "TF3CW"}', 1, "V-381")
    t = title_with("2004-c22-02", lambda a: {"name": "Billi", "callsign": None} in a["mentioned"])
    sub("2004-c22-02", '{"name": "Billi", "callsign": null}', '{"name": "Brynjólfur Jónsson", "callsign": "TF5BW"}', 1, "V-329"); calls("2004-c22-02", t, add=["TF5BW"])
    sub("2004-c22-02", '{"name": "Þorvaldur", "callsign": "TF4MM"}', '{"name": "Þorvaldur Stefánsson", "callsign": "TF4MM"}', 1, "V-331")
    t = title_with("2004-c22-05", lambda a: {"name": "Sæli", "callsign": None} in a["mentioned"])
    sub("2004-c22-05", '{"name": "Sæli", "callsign": null}', '{"name": "Ársæll Óskarsson", "callsign": "TF3AO"}', 1, "V-340")
    sub("2004-c22-05", '{"name": "Villi DX", "callsign": null}', '{"name": "Vilhjálmur Þ. Kjartansson", "callsign": "TF3DX"}', 1, "V-340")
    calls("2004-c22-05", t, add=["TF3DX"])
    for f in ["2005-c23-01", "2009-c27-01"]:
        whole(f, '"name": "Jón Þóroddur", "callsign": "TF3JA"', '"name": "Jón Þóroddur Jónsson", "callsign": "TF3JA"', "V-345/V-462")
    whole("2006-c24-05", '"name": "Yngvi", "callsign": "TF3YH"', '"name": "Yngvi Harðarson", "callsign": "TF3YH"', "V-405")
    sub("2006-c24-05", '{"name": "Stefán", "callsign": "TF3SA"}', '{"name": "Stefán Arndal", "callsign": "TF3SA"}', 1, "V-406")
    whole("2006-c24-05", '"name": "Þorvaldur", "callsign": "TF4M"', '"name": "Þorvaldur Stefánsson", "callsign": "TF4M"', "V-409")
    t = title_with("2007-c25-03", lambda a: {"name": "Billi", "callsign": None} in a["mentioned"])
    sub("2007-c25-03", '{"name": "Billi", "callsign": null}', '{"name": "Brynjólfur Jónsson", "callsign": "TF5BW"}', 1, "V-430"); calls("2007-c25-03", t, add=["TF5BW"])
    sub("2008-c26-01", '{"name": "Kristján", "callsign": "TF3KB"}', '{"name": "Kristján Benediktsson", "callsign": "TF3KB"}', why="V-433")
    whole("2008-c26-02", '"name": "Sveinn Bragi Jónsson"', '"name": "Sveinn Bragi Sveinsson"', "V-441")
    sub("2008-c26-02", '{"name": "Stefán Arnalds", "callsign": "TF3SA"}', '{"name": "Stefán Arndal", "callsign": "TF3SA"}', 1, "V-445")
    sub("2008-c26-02", '{"name": "Elena", "callsign": null}', '{"name": "Elena Boychenko", "callsign": "RV3ACA"}', 1, "V-446")
    sub("2008-c26-02", '{"name": "Helen", "callsign": "RV3ACA"}', '{"name": "Elena Boychenko", "callsign": "RV3ACA"}', 1, "V-446")
    sub("2008-c26-03", '{"name": "Sveinn", "callsign": "TF3SNN"}', '{"name": "Sveinn Bragi Sveinsson", "callsign": "TF3SNN"}', 1, "V-447")
    t = title_with("2008-c26-04", lambda a: {"name": "Anna", "callsign": None} in a["mentioned"])
    sub("2008-c26-04", '{"name": "Anna", "callsign": null}', '{"name": "Anna Henriksdóttir", "callsign": "TF3VB"}', 1, "V-452")
    sub("2008-c26-04", '{"name": "Villi", "callsign": null}', '{"name": "Vilhjálmur Í. Sigurjónsson", "callsign": "TF3VS"}', 1, "V-452")
    calls("2008-c26-04", t, add=["TF3VB", "TF3VS"])
    whole("2008-c26-04", '"name": "Þór", "callsign": "TF3GW"', '"name": "Þór Þórisson", "callsign": "TF3GW"', "V-454")
    whole("2008-c26-04", '"name": "Þór", "callsign": null', '"name": "Þór Magnússon", "callsign": "TF3TON"', "V-454")
    whole("2008-c26-04", '"name": "Jón Gunnar", "callsign": "TF3PPN"', '"name": "Jón Gunnar Harðarson", "callsign": "TF3PPN"', "V-454")
    sub("2009-c27-01", '{"name": "Vilhjálmur Freyr", "callsign": "TF3VF"}', '{"name": "Vilhjálmur Freyr Jónsson", "callsign": "TF3VF"}', 1, "V-465")
    t = title_with("2009-c27-02", lambda a: "TF5C" in a["callsigns"])
    ment("2009-c27-02", t, "Sigurður Finnbogason", "TF5C", "V-479"); ment("2009-c27-02", t, "Einar Pálsson", "TF3G", "V-479")
    calls("2009-c27-02", t, add=["TF3G", "ON4NC"])
    note("2009-c27-02", t, f"{S} (V-479): kortin eru frá TF5C (Sigurður Finnbogason, síðar TF3SF) og TF3G („OLD 3EA“, Einar Pálsson), bæði stíluð á ON4NC.")
    t = title_with("2008-c26-03", lambda a: a["title"].startswith("Framsaga formanns"))
    ment("2008-c26-03", t, "Jónas Bjarnason", "TF2JB", "V-451"); calls("2008-c26-03", t, add=["TF2JB"])

    # --- officials ----------------------------------------------------------------------------------------
    sub("2008-c26-02", '"callsign": "TF3HP", "role": "formaður", "role_text": "formaður", "year": 1993,', '"callsign": "TF3HP", "role": "formaður", "role_text": "formaður", "year": 1996,', 1, "V-442/V-480/V-481")
    sub("2007-c25-03", '"callsign": "TF3HP", "role": "formaður", "role_text": "formaður", "year": 2007, "year_end": null,', '"callsign": "TF3HP", "role": "formaður", "role_text": "formaður", "year": 1996, "year_end": 2007,', 1, "V-431")
    drop_line("2005-c23-01", '{"name": "Benedikt Guðnason", "callsign": "TF3TNT", "role": "ritari", "role_text": "ritari", "year": 2004, "year_end": null, "source": "haus"', "V-343/V-393")
    drop_line("2005-c23-01", '{"name": "Bjarni Sverrisson", "callsign": "TF3GB", "role": "meðstjórnandi", "role_text": "meðstjórnandi", "year": 2004, "year_end": null, "source": "haus"', "V-343/V-393")
    drop_line("2005-c23-02", '{"name": "Benedikt Guðnason", "callsign": "TF3TNT", "role": "ritari", "role_text": "ritari", "year": 2005, "year_end": null, "source": "haus"', "V-358/V-393")
    drop_line("2005-c23-02", '{"name": "Bjarni Sverrisson", "callsign": "TF3GB", "role": "meðstjórnandi", "role_text": "meðstjórnandi", "year": 2005, "year_end": null, "source": "haus"', "V-358/V-393")

    for f in list(raw):
        dedupe(f)
    for f, t in raw.items():
        json.loads(t)
    if "--write" in sys.argv:
        for f, t in raw.items():
            (A / f"{f}.json").write_text(t)
    print("\n".join(log))
    print(f"{len(log)} edits in {len(raw)} files" + ("" if "--write" in sys.argv else " (dry run, nothing written)"))



if "--pass2" not in sys.argv:
    pass1()

# --- second pass (run once after the first): callsigns lists for names given a callsign above ---------
if "--pass2" in sys.argv:
    raw.clear(); log.clear()
    calls("2000-c18-04", "Frá formanni", add=["LA2RR"]); calls("2000-c18-04", "Fundargerðir stjórnarfunda", add=["LA2RR"])
    calls("2001-c19-04", "Félagatal ÍRA 2001", add=["TF3T"]); calls("2008-c26-02", "Ritstjóraspjall", add=["RV3ACA"])
    calls("2008-c26-04", "Aðalfundur 2008", add=["TF3TON"])
    for f, t in raw.items():
        json.loads(t); (A / f"{f}.json").write_text(t)
    print("\n".join(log))
