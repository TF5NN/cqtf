#!/usr/bin/env python3
"""One-off: apply the answers of 2026-12-15 (data/svor/2026-12-15.txt, AI research, not confirmed by ÍRA) to data/articles/*.json.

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


S = "Samkvæmt AI-rannsókn 15.12.2026 (óstaðfest af ÍRA)"
# V-154: OCR F→P
sub("1968-d5-01", '{"name": "Kristþór B. Helgason", "callsign": "TF3TP"}', '{"name": "Kristþór B. Helgason", "callsign": "TF3TF"}', 1, "V-154")
calls("1968-d5-01", "Virkir innlendir amatörar", ren=[("TF3TP", "TF3TF")])
sub("1968-d5-01", "TP3HS→TF3HS.", "TP3HS→TF3HS, TF3TP→TF3TF (V-154).", 1, "V-154")
# V-145 / V-162 / V-192: Haraldur Sigurðsson was never TF3HS
sub("1997-c15-05", '{"name": "Haraldur Sigurðsson", "callsign": "TF3HS"}', '{"name": "Haraldur Sigurðsson", "callsign": "TF3A"}', 1, "V-162/V-192")
calls("1997-c15-05", "Þekkir einhver þessa menn", drop=["TF3HS"])
sub("1997-c15-05", '"Undir dálkinum „Úr ýmsum áttum“."', D(f"Undir dálkinum „Úr ýmsum áttum“. {S} (V-162, V-192): Haraldur Sigurðsson bar aldrei TF3HS (það var Hallgrímur Steinarsson); hann var TF3NA, síðar TF3A. „Magnús Blöndal“ er Magnús G. Blöndal."), 1, "V-162")
for n, c in [("Haraldur Sigurðsson", "TF3A"), ("Magnús G. Blöndal", "TF3MB"), ("Ásgeir Magnússon", "TF3AB")]:
    ment("1997-c15-04", "Þekkir einhver þessa menn", n, c, "V-145")
calls("1997-c15-04", "Þekkir einhver þessa menn", add=["TF3A", "TF3MB", "TF3AB"])
note("1997-c15-04", "Þekkir einhver þessa menn", f"{S} (V-145): svarað í 1997-c15-05 bls. 15 af TF3AA: frá vinstri Haraldur Sigurðsson (TF3NA, síðar TF3A), Sigurður Finnbogason TF3SF, Magnús G. Blöndal TF3MB og Ásgeir Magnússon TF3AB; líklega tekin á Vesturgötu 54, ártal óþekkt.")
# V-156: prófnefnd names
sub("1997-c15-05", '{"name": null, "callsign": "TF3KB", "role": "prófnefnd"', '{"name": "Kristján Benediktsson", "callsign": "TF3KB", "role": "prófnefnd"', 1, "V-156")
sub("1997-c15-05", '{"name": null, "callsign": "TF3LG", "role": "prófnefnd"', '{"name": "Leifur Guðmundsson", "callsign": "TF3LG", "role": "prófnefnd"', 1, "V-156")
# V-157: photo answered in next issue
for n, c in [("Ívar Þórarinsson", "TF3BV"), ("Hallgrímur Steinarsson", "TF3HS"), ("Sigrún Gísladóttir", "TF3YL"),
             ("Stefán Sæmundsson", "TF3SE"), ("Axel Sölvason", "TF3AX"), ("Kristinn Daníelsson", "TF3KD")]:
    ment("1997-c15-05", "Glæsilegur hópur amatöra", n, c, "V-157")
sub("1997-c15-05", '{"name": null, "callsign": "TF3UA"}', '{"name": "Sæmundur Þorsteinsson", "callsign": "TF3UA"}', 1, "V-157")
calls("1997-c15-05", "Glæsilegur hópur amatöra", add=["TF3BV", "TF3HS", "TF3YL", "TF3SE", "TF3AX", "TF3KD"])
note("1997-c15-05", "Glæsilegur hópur amatöra", "Fólkið á myndinni nafngreint í 1998-c16-01 bls. 15 (V-157); einn er enn óþekktur.")
# V-164: TF8-004
sub("1998-c16-02", '"TF8004", "TF5VVV"', '"TF8-004", "TF5VVV"', 1, "V-164")
ment("1998-c16-02", "Fundargerð aðalfundar ÍRA 1998", "Reidar J. Óskarsson", "TF8-004", "V-164")
# V-168: Lárus Hjalti Ásmundsson
sub("1998-c16-02", '{"name": "Lárus Hjalti", "callsign": null}', '{"name": "Lárus Hjalti Ásmundsson", "callsign": null}', 1, "V-168")
sub("1998-c16-02", '{"name": "Lárus H. Guðmundsson", "callsign": null}', '{"name": "Lárus Hjalti Ásmundsson", "callsign": null}', 1, "V-168")
# V-170: FO0FI, FO0MIZ
calls("1998-c16-02", "DX-Hornið", add=["FO0FI", "FO0MIZ"])
note("1998-c16-02", "DX-Hornið", "„FOFI“ og „FOMIZ“ eru prentuð án núllsins; rétt FO0FI og FO0MIZ (V-170).")
# V-181: Friðbjörn, TF6GI
sub("1998-c16-05", '{"name": "Þorsteinn Gunnlaugur Gíslason", "callsign": "TF6IG"}', '{"name": "Þorsteinn Gunnlaugur Gíslason", "callsign": "TF6GI"}', 1, "V-181")
sub("1998-c16-05", '{"name": "Arinbjörn", "callsign": null}', '{"name": "Friðbjörn Aðalsteinsson", "callsign": null}', 1, "V-181")
sub("1998-c16-05", '"TF3HP", "W1NSD", "TF6IG"', '"TF3HP", "W1NSD", "TF6GI"', 1, "V-181")
val(["1998-c16-05"], "W1NSD", "W2NSD", "V-180")
sub("1998-c16-05", "Þorsteins Gunnlaugs Gíslasonar, TF6IG,", "Þorsteins Gunnlaugs Gíslasonar, TF6GI,", 1, "V-181")
sub("1998-c16-05", "ásamt Arinbirni fyrsta", "ásamt Friðbirni Aðalsteinssyni fyrsta", 1, "V-181")
# V-183: Sigurður Lýðsson TF3BA
sub("1999-c17-01", '{"name": "Sigurður Lýðsson", "callsign": null}', '{"name": "Sigurður Lýðsson", "callsign": "TF3BA"}', 1, "V-183")
# V-196 / V-207: TF3VS in the officials list
sub("1999-c17-03", '{"name": "Vilhjálmur Í. Sigurjónsson", "callsign": "TF3VST", "role": "ritari"', '{"name": "Vilhjálmur Í. Sigurjónsson", "callsign": "TF3VS", "role": "ritari"', 1, "V-207")
# V-199
sub("1999-c17-02", '{"name": "Hilmar Ánason", "callsign": "TF6RXN"}', '{"name": "Hilmar Árnason", "callsign": "TF6RXN"}', 1, "V-199")
sub("1999-c17-02", '{"name": "Valimar Tryggvason", "callsign": "TF3VA"}', '{"name": "Valdimar Tryggvason", "callsign": "TF3VA"}', 1, "V-199")
# V-218: TF1JT → TF1JIT
val(["1999-c17-02"], "TF1JT", "TF1JIT", "V-218")
# V-214: author TF3AO = Ársæll Óskarsson
sub("1999-c17-04", '"authors": [{"name": null, "callsign": "TF3AO", "role": "höfundur"}]', '"authors": [{"name": "Ársæll Óskarsson", "callsign": "TF3AO", "role": "höfundur"}]', 1, "V-214")
# V-210: club name
note("1999-c17-04", "Frá formanni", f"{S} (V-210): opinbert nafn klúbbsins er Radíóklúbbur Reykjaness (TF8RX); TF7RX var kallmerki hans í IOTA-keppninni frá Vestmannaeyjum.")

for f, t in raw.items():
    json.loads(t)                      # still valid JSON
if "--write" in sys.argv:
    for f, t in raw.items():
        (A / f"{f}.json").write_text(t)
print("\n".join(log))
print(f"{len(log)} edits in {len(raw)} files" + ("" if "--write" in sys.argv else " (dry run, nothing written)"))
