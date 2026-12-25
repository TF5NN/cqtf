#!/usr/bin/env python3
"""One-off: apply the answers of 2026-12-25 (data/svor/2026-12-25.txt, AI research the user ran, not confirmed by ÍRA).

1. Records the 1,054 answers in data/review.json (status leyst, svar, svarað, svar_frá) for points still open.
2. Adds people with several callsigns to data/aliases.json; splits TF3NA (father until 1981, son from 2011).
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
DAY = "2026-12-25"
FROM = "AI-rannsókn 25.12.2026 (óstaðfest af ÍRA)"
FROM_NOTE = "skv. AI-rannsókn 25.12.2026"


def person(f, old, new, why, noted=True):
    """Correct one person (name, callsign) in every article of a file that has exactly that pair."""
    e, e2 = ({"name": n, "callsign": c} for n, c in (old, new))
    hits = [a for a in json.loads(get(f))["articles"] if e in a["mentioned"]]
    if not hits: sys.exit(f"STOP {f}: {e} not found ({why})")
    for a in hits:
        t = a["title"]
        if e2 in a["mentioned"]: dropm(f, t, e, why)
        else: asub(f, t, D(e), D(e2), why)
        if old[1] != new[1]:
            left = any(p.get("callsign") == old[1] for p in art(f, t)["mentioned"] + art(f, t)["authors"])
            if not left and new[1] and old[1] in a["callsigns"]: calls(f, t, ren={old[1]: new[1]}.items())
            elif new[1] and new[1] not in a["callsigns"]: calls(f, t, add=[new[1]])
        if noted:
            was = " ".join(x for x, y in zip(old, new) if x and x != y)
            if was: note(f, t, f"Leiðrétt úr „{was}“ {FROM_NOTE} ({why}).")


def dropm(f, title, e, why=""):
    """Remove one entry from an article's mentioned list."""
    a = art(f, title); t = get(f); i = t.index(f'"title": {D(a["title"])}'); i = t.index('"mentioned": [', i); j = t.index("]", i)
    seg = t[i:j]; x = re.escape(D(e))
    n = re.subn(r",\s*" + x, "", seg, count=1)
    if not n[1]: n = re.subn(x + r",\s*", "", seg, count=1)
    if n[1] != 1: sys.exit(f"STOP {f}: cannot drop {e}")
    raw[f] = t[:i] + n[0] + t[j:]; log.append(f"{f}: {title[:30]}: - {D(e)} {why}")


def off(f, match, change, why):
    """Change (or with None remove) the one officials entry matching all given fields."""
    d = json.loads(get(f)); hits = [o for o in d["officials"] if all(o[k] == v for k, v in match.items())]
    if len(hits) != 1: sys.exit(f"STOP {f}: {len(hits)} officials match {match}")
    if change is None:
        t = get(f); x = re.escape(D(hits[0])); i = t.index('"officials"'); j = t.index("]", i)
        n = re.subn(r",\s*" + x, "", t[i:j], count=1)
        if not n[1]: n = re.subn(x + r",\s*", "", t[i:j], count=1)
        if n[1] != 1: sys.exit(f"STOP {f}: cannot drop official {hits[0]}")
        raw[f] = t[:i] + n[0] + t[j:]; log.append(f"{f}: official - {D(hits[0])[:110]} {why}")
    else:
        sub(f, D(hits[0]), D({**hits[0], **change}), 1, why)


def tw(f, page, start=""):
    h = [a["title"] for a in json.loads(get(f))["articles"] if a["pdf_page_start"] == page and a["title"].startswith(start)]
    if len(h) != 1: sys.exit(f"STOP {f} p{page} {start}: {len(h)} articles")
    return h[0]


def articles():
    JIO = "Jón Ingvar Óskarsson"
    for f, n, v in (("2011-c29-01", None, "V-572"), ("2011-c29-02", JIO, "V-578"), ("2011-c29-03.part2", None, "V-608")):
        person(f, (n, "TF3JI"), (JIO, "TF1JI"), v)
    calls("2010-c28-01.part2", "Fundargerðir stjórnar ÍRA: Stjórnarfundur nr. 04/2009", drop=["TF3JI"])
    t = tw("2011-c29-04", 31, "Vetraráætlun"); calls("2011-c29-04", t, add=["JX5O"])
    asub("2011-c29-04", t, "Kallmerki leiðangursins (JX50/JX5O) ekki skráð, sjá review.", "Kallmerki leiðangursins er prentað JX50; rétt er JX5O (V-625).")
    t = title_with("2012-c30-01", lambda a: "DL1YFK" in a["callsigns"]); calls("2012-c30-01", t, drop=["DL1YFK"])
    person("2012-c30-01", ("Hans van de Groenendal", "ZS3AKV"), ("Hans van de Groenendaal", "ZS6AKV"), "V-638")
    person("2012-c30-01", ("Andreas Theimann", "HB9JOE"), ("Andreas Thiemann", "HB9JOE"), "V-638")
    person("2012-c30-01", ("Nicola Percin", "9A5W"), ("Nikola Percin", "9A5W"), "V-638")
    t = title_with("2012-c30-04", lambda a: "TF2IRA" in a["callsigns"]); calls("2012-c30-04", t, ren={"TF2IRA": "TF3IRA"}.items())
    person("2013-c31-02", ("Hans Konrad Kristjánsson", "TF3FK"), ("Hans Konrad Kristjánsson", "TF3FG"), "V-734/V-793")
    for f, n in (("1971-d8-02", None), ("2018-c32-01", "Skipp")):
        if n is None: n = next(p["name"] for a in json.loads(get(f))["articles"] for p in a["mentioned"] if p["callsign"] == "WA0OB")
        person(f, (n, "WA0OB"), (n, "WA0WOB"), "V-751")
    for f, n in (("2012-c30-04", "Eric"), ("2018-c32-01", "Eric"), ("2019-c33-02", None), ("2020-c34-02", None), ("2023-c37-03.part1", None), ("2025-c39-03.part2", None)):
        person(f, (n, "WA6EEQ"), ("Eric Swartz", "WA6HHQ"), "V-760")
    person("2018-c32-02.part1", (None, "N6GR"), (None, "N4GN"), "V-784")
    person("2018-c32-03.part2", (None, "N6GR"), ("Tim Totten", "N4GN"), "V-784")
    calls("2018-c32-02.part1", tw("2018-c32-02.part1", 26, "CQ WW í 70"), drop=["N6GR"])
    for f in ("2018-c32-03.part1", "2020-c34-04.part1", "2022-c36-04.part2"): whole(f, "Þór Þórsson", "Þór Þórisson", "V-812/V-1220")
    person("2018-c32-03.part2", ("Jörg Jährig", None), ("Jörg Jährig", "DJ3HW"), "V-817", noted=False)
    person("2019-c33-01.part1", ("Elísabet Shishmolina", "RA1UAW"), ("Elísabet Shishmolina", "RA1AUW"), "V-830")
    person("2019-c33-01.part2", ("Ian Pool", "G3YWX"), ("Ian Poole", "G3YWX"), "V-858")
    whole("2019-c33-02", "OZ7OM", "OZ7AM", "V-866")
    asub("2019-c33-02", "OZ7AM í Skeljanesi", "Í fyrirsögn er kallmerkið prentað OZ7AM.", "Í texta og myndatexta er kallmerkið ranglega prentað OZ7OM (V-866).")
    RB = "Reynir Björnsson"
    for f, n in (("2012-c30-02", RB), ("2019-c33-03", None), ("2019-c33-04", RB), ("2020-c34-04.part1", RB), ("2022-c36-04.part1", RB), ("2023-c37-01.part1", RB)):
        person(f, (n, "TF3RL"), (RB, "TF3JL"), "V-1096")
    calls("2021-c35-03", "Radíódót úr dánarbúi TF3GB", drop=["TF3RL"])
    OM, OS = "Ómar Magnússon", "Ölvir Styrr Sveinsson"
    f = "2019-c33-03"; t = tw(f, 41, "Fundur nr. 2")
    asub(f, t, D({"name": OM, "callsign": "TF3WZ"}), D({"name": OS, "callsign": "TF3WZ"}), "V-896"); note(f, t, f"TF3WZ er Ölvir Styrr Sveinsson, ekki Ómar Magnússon, {FROM_NOTE} (V-896).")
    off(f, {"callsign": "TF3WZ", "name": OM}, {"name": OS}, "V-896")
    for f in ("2019-c33-03", "2023-c37-01.part1", "2025-c39-02.part1"): person(f, (OM, "TF3WZ"), (OM, "TF3WK"), "V-1032")
    person("2019-c33-02", ("Guðmundur Birgir Pálsson", "TF1AK"), ("Guðmundur Birgir Pálsson", "TF3AK"), "V-903")
    person("2020-c34-01.part1", ("Sigmundur Karlsson", "TF8VE"), ("Sigmundur Karlsson", "TF3VE"), "V-975")
    for f in ("2020-c34-04.part2", "2021-c35-02.part2", "2022-c36-02"): person(f, (None, "TF1DT"), ("Þórður Adolfsson", "TF3DT"), "V-1028/V-1084")
    person("2021-c35-01.part1", ("Nina Riehtmüller", "DL3GRC"), ("Nina Riethmüller", "DL2GRC"), "V-1046/V-1368")
    person("2024-c38-01.part1", ("Nina Riehtmüller", "DL2GRC"), ("Nina Riethmüller", "DL2GRC"), "V-1046/V-1368")
    for f in ("2021-c35-01.part1", "2024-c38-01.part1"):
        a = next(a for a in json.loads(get(f))["articles"] if "Riehtmüller" in a["summary"])
        asub(f, a["title"], f'"summary": {D(a["summary"])}', f'"summary": {D(a["summary"].replace("Riehtmüller", "Riethmüller").replace("DL3GRC", "DL2GRC"))}')
    person("2021-c35-01.part1", ("Claude", "ON4CK"), ("Claude van Pottelsberghe de la Potterie", "ON7TK"), "V-1056")
    person("2021-c35-01.part1", ("Doug De Maw", "W1FB"), ("Doug DeMaw", "W1FB"), "V-1035", noted=False)
    for f in ("2021-c35-02.part1", "2024-c38-02.part1", "2026-c40-02.part1"): person(f, ("Garðar Vilberg Sveinsson", "TF8YY"), ("Garðar Valberg Sveinsson", "TF8YY"), "V-1064/V-1477")
    person("2021-c35-04.part1", ("Jóhannes Zoëga", "TF6JZ"), ("Jóhann Zoëga", "TF6JZ"), "V-1121")
    person("2021-c35-04.part2", (None, "TF3RB"), ("Kristján Benediktsson", "TF3KB"), "V-1131")
    person("2022-c36-01.part2", ("Georg Dobbs", "G3RJV"), ("George Dobbs", "G3RJV"), "V-1155")
    person("2022-c36-02", ("Lakovos Kutlumusian", "SV2RSG"), ("Iakovos Kutlumusian", "SV2RSG"), "V-1171")
    person("2022-c36-03.part1", ("Jón G. Guðmundsson", "TF3LG"), ("Jón G. Guðmundsson", "TF3LM"), "V-1181/V-1232")
    person("2022-c36-03.part1", ("Ágúst Sigurjónsson", "TF3XZ"), ("Ágúst Sigurjónsson", "TF1XZ"), "V-1230")
    for f, p in (("2022-c36-03.part1", 20), ("2022-c36-04.part1", 21)):
        t = tw(f, p, "DXCC skráning"); ment(f, t, "Sigurður Finnbogason", "TF3SF", "V-1207"); calls(f, t, add=["TF3SF"])
        note(f, t, f"Síðara „TF3SG“ í upptalningu óvirkra kallmerkja á að vera TF3SF {FROM_NOTE} (V-1207).")
    f = "2022-c36-04.part2"; person(f, ("R. Dean Straw", "KB0PEM"), ("R. Dean Straw", "N6BV"), "V-1222")
    note(f, "Bókahorn ÍRA", "Ritstjóri 24. útgáfu The ARRL Antenna Book var H. Ward Silver, N0AX; R. Dean Straw ritstýrði eldri útgáfum (V-1222).")
    calls("2022-c36-03.part1", "Stafvarpar og Internetgáttir", drop=["TF2SS-1"])
    person("2023-c37-01.part1", ("Jóhannes Tómasson", "TF3JM"), ("Jóhannes Magnússon", "TF3JM"), "V-1256")
    person("2023-c37-02", ("Pier Albert Kaspersma", "TF3KPN"), ("Pier Albert Kaspersma", "TF3PKN"), "V-1271")
    calls("2024-c38-01.part2", title_with("2024-c38-01.part2", lambda a: "TF3VA" in a["callsigns"]), drop=["TF3VA"])
    calls("2024-c38-02.part1", "Uppfærð DXCC staða TF kallmerkja", add=["TF5SV"])
    person("2025-c39-02.part1", ("Guðmundur Birkir Pálsson", "TF3AK"), ("Guðmundur Birgir Pálsson", "TF3AK"), "V-1455")
    f = "2025-c39-03.part1"; t = tw(f, 14, "Flóamarkaður"); dropm(f, t, {"name": None, "callsign": "TF3TX"}, "V-1478"); calls(f, t, drop=["TF3TX"])
    note(f, t, f"„TF3TX“ í blaðinu er prentvilla fyrir TF1TX {FROM_NOTE} (V-1478).")
    person("2025-c39-02.part2", ("Henning Andresen", "OU1I"), ("Henning Andresen", "OU2I"), "V-1503")
    person("2025-c39-04", ("Luciana Lucini", "IK2QPO"), ("Luciano Lucini", "IK2QPO"), "V-1523")
    person("2026-c40-01.part1", ("Markus Johannes Pluta", "TF3MJT"), ("Markus Johannes Pluta", "TF3MJP"), "V-1545/V-1562")
    person("2026-c40-01.part1", ("Birgir Freyr Birgisson", "TF3BR"), ("Birgir Freyr Birgisson", "TF3BF"), "V-1553")
    person("2026-c40-03.part2", ("Óskar Hauksson", "TF3OH"), ("Óskar Ólafur Hauksson", "TF3OH"), "V-1630", noted=False)
    person("2026-c40-04", ("Vala Dröfn Konráðsdóttir", "TF3VD"), ("Vala Dröfn Hauksdóttir", "TF3VD"), "V-1640/V-1657")
    person("1996-c14-01", ("Vala Dröfn Konráðsdóttir", "TF3VDT"), ("Vala Dröfn Hauksdóttir", "TF3VDT"), "V-1640/V-1657")
    f = "1996-c14-01"; a = art(f, "Ný kallmerki"); asub(f, a["title"], f'"summary": {D(a["summary"])}', f'"summary": {D(a["summary"].replace("Vala Dröfn Konráðsdóttir", "Vala Dröfn Hauksdóttir"))}')
    person("2026-c40-04", ("Hrafnkell Magnússon", "TF3HR"), ("Hrafnkell Eiríksson", "TF3HR"), "V-1656")
    f = "2026-c40-04"; a = title_with(f, lambda a: "slagtinnu" in a["title"].lower())
    asub(f, a, '"authors": []', '"authors": [{"name": "Kristján Benediktsson", "callsign": "TF3KB", "role": "höfundur"}]', "V-1655"); calls(f, a, add=["TF3KB"])
    note(f, a, f"Höfundur {FROM_NOTE} (V-1655), eftir gamanundirskrift í upphaflegri birtingu 1976.")
    for f, n in (("2005-c23-02", "Henry Arnar Hálfdansson"), ("2006-c24-02", "Henry Hálfdansson")):
        person(f, (n, "TF3HY"), (n, "TF3HRY"), "V-427/V-485")
    f = "2019-c33-03"; person(f, (None, "VS6NG"), (None, "VS7NG"), "V-891"); person(f, (None, "VS7AC"), (None, "VS6AC"), "V-891")
    person(f, ("Kristinn K. Daníelsson", "TF5KD"), ("Kristinn V. Daníelsson", "TF5KD"), "V-905")
    person("2010-c28-02.part2", ("Kristinn K. Daníelsson", "TF3KD"), ("Kristinn V. Daníelsson", "TF3KD"), "V-905")
    # Earlier holders of reissued callsigns, named in issues printed after the reissue: keep the name only, so that
    # build.py does not merge them with the present holder (the callsign stays in the article's own list).
    for f in ("2024-c38-02.part2", "2025-c39-04"): person(f, ("Gunnar Einarsson", "TF3HG"), ("Gunnar Einarsson", None), "V-1524", noted=False)
    for f in ("2024-c38-02.part2", "2025-c39-04"):
        note(f, title_with(f, lambda a: {"name": "Gunnar Einarsson", "callsign": None} in a["mentioned"]), "Gunnar Einarsson bar TF3HG 1947; kallmerkið er nú Helga Gunnarssonar (V-1524).")
    for f in ("2018-c32-01", "2019-c33-03", "2020-c34-04.part2", "2021-c35-03", "2021-c35-04.part1", "2023-c37-03.part2", "2026-c40-01.part1"):
        ts = [a["title"] for a in json.loads(get(f))["articles"] if {"name": "Sveinn Guðmundsson", "callsign": "TF3SG"} in a["mentioned"]]
        person(f, ("Sveinn Guðmundsson", "TF3SG"), ("Sveinn Guðmundsson", None), "V-752", noted=False)
        for t in ts: note(f, t, "Sveinn Guðmundsson bar TF3SG til 2004; kallmerkið er nú sonar hans, Guðmundar (V-752).")
    # --- officials --------------------------------------------------------------------------------------
    off("2011-c29-03.part2", {"name": "Hrafnkell Eiríksson"}, {"callsign": "TF3HR", "year": 2009, "year_end": 2010}, "V-610")
    off("2011-c29-04", {"callsign": "TF3SG", "page": 6}, None, "V-614")
    off("2012-c30-03", {"callsign": "TF3A", "role": "heiðursfélagi"}, {"year": 2006}, "V-668")
    off("2012-c30-03", {"callsign": "TF3XUU"}, {"year": 1985, "year_end": 1986}, "V-672")
    off("2012-c30-03", {"callsign": "TF3TNT", "role": "ritari"}, {"year_end": 2004}, "V-675")
    off("2012-c30-03", {"callsign": "TF3TNT", "role": "meðstjórnandi"}, {"year": 2004}, "V-675")
    off("2013-c31-03", {"callsign": "TF3CY", "role": "meðstjórnandi"}, {"name": "Benedikt Sveinsson", "role": "gjaldkeri", "role_text": "gjaldkeri (hvarf úr stjórn á starfsárinu)"}, "V-744/V-787")
    off("2013-c31-02", {"callsign": "TF3EL", "role": "gjaldkeri"}, None, "V-785")
    off("2018-c32-03.part1", {"callsign": "TF3JB", "year": 1983}, {"year": 1988}, "V-813")
    off("2018-c32-03.part2", {"callsign": "TF3DC", "role": "prófnefnd"}, None, "V-774")
    off("2020-c34-03.part1", {"callsign": "TF3AB", "role": "heiðursfélagi"}, None, "V-987")
    off("2021-c35-01.part1", {"callsign": "TF1A", "role": "VHF-stjóri"}, None, "V-1042/V-1052")
    off("2022-c36-04.part1", {"callsign": "TF3JB", "role": "ritstjóri"}, None, "V-1201")
    off("2025-c39-01", {"callsign": "TF3KB", "role": "formaður"}, {"year_end": 1976}, "V-1431")


def aliases():
    p = R / "data/aliases.json"; t = p.read_text()
    def rep(old, new):
        nonlocal t
        if t.count(old) != 1: sys.exit(f"STOP aliases: {old[:70]!r} found {t.count(old)} times")
        t = t.replace(old, new); log.append(f"aliases: {old[:60]} → {new[:60]}")
    rep('["TF3A", "TF3NA"], "src": "V-145, V-162, V-192"', '["TF3A", {"call": "TF3NA", "to": 2010}], "src": "V-145, V-162, V-192; V-904 (TF3NA er nú sonar hans, Hauks Þórs)"')
    rep('["TF3FT", "TF3FTN", "TF4FT"], "src": "V-266"', '["TF1FT", "TF3FT", "TF3FTN", "TF4FT"], "src": "V-266; V-1454, V-1514 (TF1FT frá 2025)"')
    rep('["TF5SJ", "LA0BX"], "src": "V-254, V-270"', '["TF5SJ", "LA0BX", "SA4BTD"], "src": "V-254, V-270; V-619"')
    rep('["TF8KD", "TF3KD", "OZ2TF"], "src": "V-401"', '["TF8KD", "TF3KD", "OZ2TF", "TF5KD"], "src": "V-401; V-905 (TF5KD í blöðum 2018–2019 er líklega misritun)"')
    rep('["TF8SM", "TF8SMT"], "src": "V-152"', '["TF8SM", "TF8SMT", "TF3SM"], "src": "V-152; V-560"')
    have = {c if isinstance(c, str) else c["call"] for g in json.loads(t)["people"] for c in g["calls"]}
    new = []
    for name, cs, src in [
        ("Sigurður R. Jakobsson", ["TF3CW", "TF1CW", "TF2CW"], "V-576, V-582, V-719"),
        ("Claudio Corcione", ["TF2CL", "TF3CL", "KJ4MLX", "IC8BNR"], "V-579"),
        ("Jón Þóroddur Jónsson", ["TF3JA", "TF1JA"], "V-560, V-580"),
        ("Matthías Björnsson", ["TF3MF", "TF5MF"], "V-581"),
        ("Þórður Ívarsson", ["TF5PX", "TF3PXT"], "V-583"),
        ("Eric Lund", ["SM6JSM", "SM0JSM"], "V-645"),
        ("Tommi Laukka", ["TF8TL", "SM7TAZ"], "V-647"),
        ("Ari Þórólfur Jóhannesson", ["TF1A", "TF3ARI"], "V-791"),
        ("Árni Freyr Rúnarsson", ["TF8RN", "TF8RNN"], "V-792"),
        ("Haraldur Þórðarson", ["TF3HP", "TF8HP"], "V-794, V-962"),
        ("Hinrik Vilhjálmsson", ["TF3VH", "TF3VHN"], "V-795"),
        ("Málfríður Haraldsdóttir", ["TF3FH", "TF3FHT"], "V-796"),
        ("Jón E. Berg", ["TF5J", "TF5DZ"], "V-846"),
        ("Steve B. Petersen", ["TF9TQ", "OZ1BTQ"], "V-844, V-847"),
        ("Þorvaldur Bjarnason", ["TF3TB", "TF3TBT"], "V-848"),
        ("Birgir Thomsen", ["TF3BT", "TF1BT"], "V-901"),
        ("Erik Finskas", ["TF3EY", "OH2LAK"], "V-902"),
        ("Haukur Þór Haraldsson", [{"call": "TF3NA", "from": 2011}, "TF3NAN"], "V-904 (TF3NA var áður föður hans, Haraldar Sigurðssonar)"),
        ("Simon Brown", ["G4ELI", "HB9DRV"], "V-976"),
        ("Ómar Magnússon", ["TF3WK", "OZ1OM"], "V-896, V-1032"),
        ("Samúel Þór Guðjónsson", ["TF3SUT", "TF2SUT"], "V-1033"),
        ("Davíð Víðisson", [{"call": "TF3EZ", "from": 2020}, "TF3DEN"], "V-1087"),
        ("John P. Costas", ["W2CRR", "K2EN"], "V-1088"),
        ("Arngrímur Jóhannsson", ["TF5AD", "TF3AD"], "V-1231"),
        ("Kristján J. Gunnarsson", ["TF4WD", "TF9ZG"], "V-1233"),
        ("Pier Albert Kaspersma", ["TF1PA", "TF3PKN"], "V-1271"),
        ("Steve Telenius-Lowe", ["PJ4DX", "9M6DXX", "G4JVG"], "V-1272"),
        ("Soffía Ákadóttir", ["TF3GK", "TF3GKT"], "V-1320"),
        ("Alex M. Senchurov", ["TF3UT", "UT4EK"], "V-1418"),
        ("Henning Andresen", ["OZ2I", "OU2I"], "V-1503"),
    ]:
        for c in cs:
            c = c if isinstance(c, str) else c["call"]
            if c in have and c != "TF3NA": sys.exit(f"STOP aliases: {c} already in a group")
        new.append(D({"name": name, "calls": cs, "src": src})); log.append(f"aliases: + {name} {cs}")
    i = t.index("\n ],"); t = t[:i] + ",\n  " + ",\n  ".join(new) + t[i:]
    rep("AI-rannsóknir 14., 15., 17. og 19.12.2026", "AI-rannsóknir 14., 15., 17., 19. og 25.12.2026")
    json.loads(t)
    return p, t


def answers():
    txt = (R / "data/svor/2026-12-25.txt").read_text()
    ans, cur = {}, None
    for line in txt.splitlines():
        m = re.match(r"(V-\d+)(?: \([^)]*\))?: (.*)", line)
        if m: cur = m.group(1); ans[cur] = m.group(2).strip(); continue
        if cur and line.strip() and not line.startswith("Ósvarað"): ans[cur] += " " + line.strip()
        if line.startswith("Ósvarað"): cur = None
    p = R / "data/review.json"; reg = json.load(open(p)); byid = {v["id"]: v for v in reg["items"].values()}
    done, skip = [], []
    for i, a in ans.items():
        v = byid.get(i)
        if not v: sys.exit(f"STOP review: {i} not in registry")
        if v["status"] != "opið": skip.append(i); continue
        v.update(status="leyst", svar=a, svarað="2026-12-25", svar_frá=FROM); done.append(i)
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

# Done by hand right after this script (2026-12-25), to keep the two holders of TF3T apart: aliases.json (Sveinn Guðmundsson
# TF3T to 2012, Benedikt Sveinsson TF3T from 2013), Sveinn's four officials entries in 2018-c32-01, 2020-c34-04.part2 and
# 2021-c35-03 now by name only, and Benedikt's 2012 entry in 2019-c33-02 as TF3CY (his callsign then).
# V-1658 (new after the name fix V-905) was closed with the answer to V-905.
