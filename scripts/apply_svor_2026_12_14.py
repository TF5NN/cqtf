#!/usr/bin/env python3
"""One-off: apply the club's answers of 2026-12-14 (data/svor/2026-12-14.txt) to data/articles/*.json.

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


S = "Samkvæmt AI-rannsókn 14.12.2026 (óstaðfest af ÍRA)"
# --- names --------------------------------------------------------------------------------------------
sub("1968-d5-01", "Jóhannes Hallvarðsson", "Jóhann Hallvarðsson", why="V-006")
for f in ["1968-d5-01", "1969-d6-01", "1970-d7-01", "1971-d8-01", "1975-d10-01"]:
    for v in ["Jóhannes Jóhannesen", "Jóhannes Jóhannessen", "Jóhannes Jóhannesson"]:
        if D(v) in get(f):
            val([f], v, "Jóhannes Johannessen", "V-008")
for v in ["Matthías Hagvaag", "Mathias Hagvaag", "Mattías Hagvaag"]:
    val([f.stem for f in sorted(A.glob("*.json")) if D(v) in f.read_text()], v, "Mathías Hagvaag", "V-067")
val(["1977-d13-01"], "Guðmundur H. Ágústsson", "Guðmundur H. Ákason", "V-104")
sub("1996-c14-01", '{"name": "Benedikt", "callsign": null', '{"name": "Benedikt Sveinsson", "callsign": "TF3BNT"', why="V-147")
sub("1971-d8-01", '{"name": "Ívar Þorsteinsson", "callsign": null', '{"name": "Ívar Þorsteinsson", "callsign": "TF3IS"', why="V-012")
sub("1994-c12-02", '{"name": "Erling Guðnason", "callsign": null', '{"name": "Erling Guðnason", "callsign": "TF3EET"', why="V-121")
for f in ["1965-d2-01", "1967-d4-01", "1977-d13-01"]:
    sub(f, '{"name": null, "callsign": "TF3PI"', '{"name": "Páll Gröndal", "callsign": "TF3PI"', why="V-002")

# --- callsigns -----------------------------------------------------------------------------------------
val(["1975-d11-01"], "TF3EZ", "TF3EL", "V-024/V-099")
val(["1975-d11-01", "1975-d11-02"], "TF3ZH", "TF3LH", "V-032/V-111")
val(["1975-d11-01"], "CZ20", "CZ2O", "V-021")
val(["1977-d13-01"], "TF3MSN", "TF3DAN", "V-104")
val(["1980-c2-03", "1980-c2-05", "1980-c2-06"], "TF5KB", "TF3KB", "V-050/V-085")
val(["1980-c2-06"], "TF5LG", "TF3LG", "V-050")
sub("1980-c2-05", '{"name": null, "callsign": "TF5SA"', '{"name": "Helgi V. Karlsson", "callsign": "TF3RA"', 1, "V-047")
val(["1980-c2-05"], "TF5SA", "TF3RA", "V-047")
val(["1988-c6-01"], "JR8OM", "JA8JOM", "V-068")
val(["1989-c7-01"], "TF3EAN", "TF3AEN", "V-072/V-149")
sub("1975-d11-02", '{"name": null, "callsign": "TF3EL"', '{"name": "Björgúlfur Bachmann", "callsign": "TF3EL"', 1, "V-024")
calls("1970-d7-03", "Heimsókn erlendra amatöra", drop=["DL2LA"])
calls("1980-c2-07", "TF1", drop=["TF2HN"])
calls("1973-d9-01", "Gagnkvæmar leyfisveitingar", add=["OZ2CJ"])
calls("1979-c1-04", "DX fréttir", add=["M1D", "JY1", "OH2BP/OH0"][:2])
calls("1979-c1-06", "DX-fréttir", add=["UK9OAA"])
calls("1986-c5-01", "Frá aðalfundi", add=["TF1PSN", "TF3TTN"])

# --- people added / merged ---------------------------------------------------------------------------
sub("1973-d9-01", '{"name": "Dick L. Baldwin", "callsign": null}',
    '{"name": "Dick L. Baldwin", "callsign": null},\n        {"name": "C. J. Jensen", "callsign": "OZ2CJ"}', 1, "V-017")
t = get("1975-d11-02")
i = t.index('"title": "DX hornið"')
j = t.index('{"name": "Óli", "callsign": "TF3AW"},', i)
raw["1975-d11-02"] = (t[:j] + '{"name": "Ívar Þórarinsson", "callsign": "TF3BV"},\n        '
                      '{"name": "Kristþór B. Helgason", "callsign": "TF3TF"},\n        ' + t[j:])
log.append("1975-d11-02: DX hornið + TF3BV Ívar Þórarinsson, TF3TF Kristþór B. Helgason V-026")
sub("1982-d17-01", '{"name": null, "callsign": "TF5TP"}', '{"name": "Þórhallur Pálsson", "callsign": "TF5TP"}', 1, "V-057")
sub("1982-d17-01", ',\n        {"name": "Tóti", "callsign": null}', "", 1, "V-057")

# --- notes: say what the club confirmed --------------------------------------------------------------
note("1970-d7-03", "Heimsókn erlendra amatöra", f"{S} (V-011): Heino er DL2EA (Heinrich Bongers); DL2LA er prentvilla og TF3TRA á að vera TF3IRA.")
note("1975-d11-02", "Orðsending frá gjaldkera", f"{S} (V-024): Björgúlfur Bachmann átti TF3EL; TF3EZ er prentvilla.")
note("1975-d11-02", "DX hornið", f"{S} (V-026): TF3BV/TF3TF eru tveir menn, Ívar Þórarinsson og Kristþór B. Helgason.")
note("1976-d12-01", "Frá ritstjórn", f"{S} (V-029): TF3EL er rétt.")
note("1976-d12-01", "Aðalfundur 1976", f"{S} (V-032): TF3LH er rétt; TF3ZH er prentvilla.")
note("1977-d13-01", "Nýir leyfishafar", f"{S} (V-104): Guðmundur H. Ákason, TF3DAN; nafn og kallmerki prentuð rangt í þessu blaði, leiðrétt í 1978-d14-01.")
note("1977-d13-01", "Nýir félagsmenn", f"{S} (V-104): rétt kallmerki er TF3DAN (TF3MSN var prentvilla, leiðrétt í 1978-d14-01).")
note("1980-c2-05", "Frá gjaldkera", f"{S} (V-047): TF5SA er OCR-villa fyrir TF3RA, Helga V. Karlsson.")
note("1980-c2-06", "Aðrir TF-útileikarnir", f"{S} (V-050): TF5KB er OCR-villa fyrir TF3KB.")
note("1980-c2-06", "Embættismenn Í.R.A.", f"{S} (V-050): TF5KB og TF5LG eru OCR-villur fyrir TF3KB og TF3LG.")
note("1980-c2-07", "TF1", f"{S} (V-051): TF2HN er prentvilla fyrir TF3HN.")
note("1982-d17-01", "Í minningu Dísu", f"{S} (V-057): „Tóti“ er Þórhallur Pálsson, TF5TP, eiginmaður Dísu.")
note("1973-d9-01", "Gagnkvæmar leyfisveitingar", f"{S} (V-017): „O2CJ“ er OZ2CJ (Carl Johan Jensen, Randers).")
note("1979-c1-04", "DX fréttir", f"{S} (V-039): M1D (San Marínó) og JY1 (Hussein Jórdaníukonungur) eru gild kallmerki; „OH2BP/OH^“ er OH2BP/OH0.")
note("1979-c1-06", "DX-fréttir", f"{S} (V-042): „UK90AA/UI8“ er UK9OAA/UI8.")
note("1986-c5-01", "Frá aðalfundi", f"{S} (V-065): TF1PSN og TF3TTN voru rétt prentuð nýliðakallmerki.")
note("1988-c6-01", "Ísjaka-Ísland", f"{S} (V-068): „JR8OM“ er JA8JOM.")
note("1989-c7-01", "Núverandi nýliðar", f"{S} (V-072): Elías H. Árnason er TF3AEN (TF3EAN er prentvilla); TF3ATN og TF3ATT eru bæði rétt, á sitt hvorum tíma.")
note("1994-c12-02", "Gervihnettir fyrir alla", "Samkvæmt AI-rannsókn 14.12.2026 (V-122) að ártölin í greininni eru röng: Spútnik 1 fór á loft 4. október 1957 og OSCAR 1 12. desember 1961.")

for f, t in raw.items():
    json.loads(t)                      # still valid JSON
if "--write" in sys.argv:
    for f, t in raw.items():
        (A / f"{f}.json").write_text(t)
print("\n".join(log))
print(f"{len(log)} edits in {len(raw)} files" + ("" if "--write" in sys.argv else " (dry run, nothing written)"))
