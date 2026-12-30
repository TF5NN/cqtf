#!/usr/bin/env python3
"""One-off: apply the answers of 2026-12-30 from Jónas Bjarnason, TF3JB, chairman of ÍRA (data/svor/2026-12-30-TF3JB.txt).

1. Records them in data/review.json. The 25 points he had already answered on 2026-12-14 are repeated in the list
   and only checked for being the same. "Veit ekki" and the points in KEEP_OPEN get the answer but stay open.
2. Edits data/articles/*.json (authors, translators, people on photos, callsigns, notes) and data/aliases.json.
Every edit must find its target, or the script stops before writing anything. Dry run unless --write.
"""
import json, re, sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
A = R / "data/articles"
DAY, FROM = "2026-12-30", "Jónas Bjarnason, TF3JB, formaður ÍRA (30.12.2026)"
S = "Staðfest af TF3JB 30.12.2026"
# Answered, but the answer does not fit the calendar (V-771: 4 May 2018 was a Friday, the text says Thursday evening;
# V-1622: 14 June 2026 was a Sunday, he says Saturday), and V-074: he offered to go over the list later.
KEEP_OPEN = {"V-059", "V-074", "V-771", "V-1622"}
D = lambda v: json.dumps(v, ensure_ascii=False)
raw, log, dec = {}, [], json.JSONDecoder()


def stop(m):
    sys.exit("STOP " + m)


def get(f):
    if f not in raw:
        raw[f] = (A / f"{f}.json").read_text()
    return raw[f]


def span(f, title):
    """(start, end) of one article object, found by its exact title."""
    t = get(f); base = t.index('"articles":'); key = f'"title": {D(title)}'
    if t.count(key, base) != 1:
        stop(f"{f}: {t.count(key, base)} articles titled {title!r}")
    i = t.rindex("{", 0, t.index(key, base))
    return i, dec.raw_decode(t, i)[1]


def put(f, title, field, fn):
    """Replace one field of one article; the rest of the file keeps its formatting."""
    i, j = span(f, title); o = raw[f][i:j]
    k = o.index(f'"{field}": ') + len(field) + 4
    old, e = dec.raw_decode(o, k)
    new = fn(old)
    if new == old:
        stop(f"{f} {title}: {field} unchanged")
    txt = D(new)
    if field == "mentioned" and new:
        txt = "[\n" + ",\n".join("        " + D(p) for p in new) + "\n      ]"
    raw[f] = raw[f][:i] + o[:k] + txt + o[e:] + raw[f][j:]
    log.append(f"{f} | {title[:40]} | {field}: " + (D([p for p in new if p not in old]) if isinstance(new, list) else new[-110:]))


def note(f, title, text):
    put(f, title, "notes", lambda n: f"{(n or '').rstrip()} {S} {text}".strip())


def author(f, title, name, call, role):
    put(f, title, "authors", lambda a: a + [{"name": name, "callsign": call, "role": role}])
    calls = json.loads(raw[f][slice(*span(f, title))])["callsigns"]
    if call not in calls:
        put(f, title, "callsigns", lambda c: c + [call])


def people(f, title, ps):
    put(f, title, "mentioned", lambda m: m + [{"name": n, "callsign": c} for n, c in ps if c not in {x["callsign"] for x in m}])
    put(f, title, "callsigns", lambda cs: cs + [c for _, c in ps if c and c not in cs])


def swap(f, title, field, old, new):
    def go(v):
        s = D(v)
        if s.count(old) != 1: stop(f"{f} {title}: {old!r} found {s.count(old)} times in {field}")
        return json.loads(s.replace(old, new))
    put(f, title, field, go)


def uncall(f, title, call):
    put(f, title, "callsigns", lambda c: [x for x in c if x != call])


def line(f, old, new):
    t = get(f)
    if t.count(old) != 1: stop(f"{f}: {old[:70]!r} found {t.count(old)} times")
    raw[f] = t.replace(old, new); log.append(f"{f} | {old[:60]} → {new[:90]}")


JB, JB2 = ("Jónas Bjarnason", "TF3JB"), ("Jónas Bjarnason", "TF2JB")

# --- authors, translators, photographers ---------------------------------------------------------------
author("1998-c16-02", "Verður hætt við CW", "Haraldur Þórðarson", "TF3HP", "þýðandi")
note("1998-c16-02", "Verður hætt við CW", "(V-171): TF3HP þýddi greinina.")
author("1998-c16-04", "Heimsókn hjá TF3EA í Reykjavík", "Sigfús Jónsson", "LA0BX", "þýðandi")
note("1998-c16-04", "Heimsókn hjá TF3EA í Reykjavík", "(V-176): Sigfús, LA5SJ/LA0BX, þýddi greinina.")
author("1999-c17-01", "Loftnetið", "Vilhjálmur Í. Sigurjónsson", "TF3VS", "þýðandi")
note("1999-c17-01", "Loftnetið", "(V-184): TF3VS þýddi.")
note("2004-c22-01", "Turninn", "(V-325): TF3VS þýddi.")
author("2006-c24-03", "TF3GB heiðraður", "Hrafnkell Eiríksson", "TF3HR", "höfundur")
note("2006-c24-03", "TF3GB heiðraður", "(V-384): höfundur er TF3HR; greinin er óundirrituð.")
author("2009-c27-03", "Að loknum aðalfundi 2009", "Kristinn Andersen", "TF3KX", "höfundur")
note("2009-c27-03", "Að loknum aðalfundi 2009", "(V-491): höfundur er TF3KX; pistillinn er óundirritaður.")
author("2009-c27-03", "Frá opnun fjarskiptaminjasafns að Skógum", *JB2, "höfundur")
swap("2009-c27-03", "Frá opnun fjarskiptaminjasafns að Skógum", "notes", "Höfundur ekki nafngreindur (sjá review).", "Höfundur er ekki nafngreindur í blaðinu.")
note("2009-c27-03", "Frá opnun fjarskiptaminjasafns að Skógum", "(V-497): höfundur er TF2JB.")
author("2019-c33-02", "Fróðleikspunktar um CQ TF", *JB, "höfundur")
swap("2019-c33-02", "Fróðleikspunktar um CQ TF", "notes", "Höfundur er ekki nefndur.", "Höfundur er ekki nefndur í blaðinu.")
note("2019-c33-02", "Fróðleikspunktar um CQ TF", "(V-882): höfundur er TF3JB.")
author("2021-c35-01.part1", "TF6GI 1958", *JB, "höfundur")
note("2021-c35-01.part1", "TF6GI 1958", "(V-1048): höfundur er TF3JB; greinin er óundirrituð.")
author("2021-c35-01.part2", "Aukin þátttaka í keppnum 2020", *JB, "höfundur")
note("2021-c35-01.part2", "Aukin þátttaka í keppnum 2020", "(V-1050): höfundur er TF3JB; greinin er óundirrituð.")
T = "Ljósmynd: TF6GE og TF3WK í heimsókn hjá TFY á Seyðisfirði"
author("2022-c36-01.part2", T, "Ómar Magnússon", "TF3WK", "ljósmyndir")
note("2022-c36-01.part2", T, "(V-1156): TF3WK tók myndina sumarið 2021.")
T = "Aurora – Norðurljós – Dagar á ári – Samanburður við nágrannalöndin"
author("2022-c36-02", T, *JB, "samantekt")
note("2022-c36-02", T, "(V-1167): upplýsingarnar voru á glæru í erindi TF3CW og TF3Y 17. febrúar 2011; TF3JB tók textann saman.")

# --- people on photos ------------------------------------------------------------------------------------
people("2004-c22-01", "Frá skemmtikvöldi ÍRA 24.01.04", [
    ("Stefán Arndal", "TF3SA"), ("Ólafur Þ. Guðjónsson", "TF3MX"), ("Guðlaugur K. Jónsson", "TF8GX"), ("Ársæll Óskarsson", "TF3AO"),
    ("Sigurður Smári Hreinsson", "TF8SM"), ("Jón G. Bergsson", "TF3JX"), (None, "TF3JK"), ("Baldvin Þórarinsson", None),
    ("Málfríður Haraldsdóttir", "TF3FHT"), ("Haraldur Þórðarson", "TF3HP"), ("Sveinn Bragi Sveinsson", "TF3SNN")])
note("2004-c22-01", "Frá skemmtikvöldi ÍRA 24.01.04", "(V-327), fólk á myndunum: (1) TF3SA, TF3MX, TF8GX, TF3AO og TF8SM; (2) TF3JX, TF8GX, TF3JK, "
     "TF8SM og „TF3BG“ (líklega TF3GB, því Bjarni Gíslason TF3BG lést 1981; óstaðfest); (3) TF3-033, TF3FHT, TF3MX, TF3HP og TF3SNN.")
# TF3IG in the answer: Guðmundur Ingi Hjálmtýsson, who was still TF3IGN in January 2009 (aliases.json, V-551)
people("2009-c27-01", "Nýr sjakkur opnaður", [
    ("Halldór Christensen", "TF3GCN"), ("Stefán Arndal", "TF3SA"), ("Ársæll Óskarsson", "TF3AO"), ("Guðmundur Sveinsson", "TF3SG"),
    ("Yngvi Harðarson", "TF3Y"), ("Hrafnkell Eiríksson", "TF3HR"), ("Jón Gunnar Harðarson", "TF3PPN"), ("Sveinn Bragi Sveinsson", "TF3SNN"),
    ("Haraldur Þórðarson", "TF3HP"), ("Bjarni Sverrisson", "TF3GB"), ("Málfríður Haraldsdóttir", "TF3FHT"),
    ("Guðmundur Ingi Hjálmtýsson", "TF3IGN"), ("Gísli G. Ófeigsson", "TF3G")])
note("2009-c27-01", "Nýr sjakkur opnaður", "(V-470), á myndunum: (1) TF3GCN og TF3SA; (2) TF3AO; (3) RF magnari; (4) TF3SG og TF3Y; (5) TF3HR, TF3PPN og TF3SNN; "
     "(6) TF3HP og TF3SA; (7) TF3GB; (8) TF3FHT; (9) TF3IG (líklega Guðmundur Ingi, þá TF3IGN); (10) TF3G; (11) TF3AO og TF3SNN; (12) TF3SNN.")

# --- names, callsigns, offices ---------------------------------------------------------------------------
swap("1947-u10-01", "Stjórnarkosning og fleira", "mentioned", '{"name": "Magnús Magnússon", "callsign": null}', '{"name": "Magnús Magnússon", "callsign": "TF7MC"}')
put("1947-u10-01", "Stjórnarkosning og fleira", "callsigns", lambda c: c + ["TF7MC"])
note("1947-u10-01", "Stjórnarkosning og fleira", "(V-586): Magnús Magnússon í fræðslunefnd er sá sem síðar fékk TF7MC.")
line("1947-u10-01", '"name": "Magnús Magnússon",\n   "callsign": null,\n   "role": "annað"', '"name": "Magnús Magnússon",\n   "callsign": "TF7MC",\n   "role": "annað"')
T = "EME: Jörð – Tungl – Jörð á 6 metra bandinu"
put("2010-c28-04", T, "mentioned", lambda m: [p for p in m if p["callsign"] != "W1GJ"])
uncall("2010-c28-04", T, "W1GJ")
note("2010-c28-04", T, "(V-558): „W1GJ“ er prentvilla fyrir W7GJ.")
line("2018-c32-01", '"callsign": "TF3DC", "role": "stöðvarstjóri", "role_text": "sá um að halda stöð félagsins í loftinu"',
     '"callsign": "TF3DC", "role": "annað", "role_text": "sá um að halda stöð félagsins í loftinu (ekki formlega skipaður stöðvarstjóri)"')
note("2018-c32-01", "Skýrsla um starfsemi ÍRA 2017–2018", "(V-763): TF3DC var ekki formlega skipaður stöðvarstjóri TF3IRA.")
T = "Vel heppnað erindi TF3T í Skeljanesi"
swap("2026-c40-01.part1", T, "mentioned", '{"name": "Sveinbjörn Antonsson", "callsign": null}', '{"name": "Þröstur Ingi Antonsson", "callsign": "TF1TX"}')
swap("2026-c40-01.part1", T, "notes", " Nafnið Sveinbjörn Antonsson er ritað eins og í blaðinu.", "")
put("2026-c40-01.part1", T, "callsigns", lambda c: c + ["TF1TX"])
note("2026-c40-01.part1", T, "(V-1543): „Sveinbjörn Antonsson“ á að vera Þröstur Ingi Antonsson, TF1TX.")
for f, t, v in (("2021-c35-02.part1", "Ágæt mæting og góður gestur í Skeljanesi", "V-1063"),
                ("2023-c37-04.part2", "Fundargerð stjórnarfundar nr. 3, 20. júlí 2023", "V-1331"),
                ("2026-c40-03.part1", "Flóamarkaður að vori", "V-1616"),
                ("2026-c40-03.part1", "Opið hús í Skeljanesi (2. júlí)", "V-1616")):
    uncall(f, t, "TF1T")
    note(f, t, f"({v}): TF1T er prentvilla; Benedikt Sveinsson er TF3T.")

# --- numbers and dates that stand in a summary -------------------------------------------------------------
swap("2012-c30-04", "Vita- og vitaskipahelgin 2012", "summary", "náðust tæplega 400 sambönd", "náðust um 300 sambönd")
note("2012-c30-04", "Vita- og vitaskipahelgin 2012", "(V-705): um 300 sambönd er rétt; „tæplega 400“ var ágiskun áður en talið var í dagbókinni.")
swap("2020-c34-04.part1", "VHF/UHF leikar 2020", "summary", "Virkar stöðvar voru 17", "Virkar stöðvar voru 16")
note("2020-c34-04.part1", "VHF/UHF leikar 2020", "(V-1014): 16 stöðvar voru virkar en 17 voru skráðar til leiks; í blaðinu stendur 17.")
swap("2024-c38-03", "Páskaleikar ÍRA 2024", "summary", "Alls voru 732 sambönd", "Alls voru 741 samband")
note("2024-c38-03", "Páskaleikar ÍRA 2024", "(V-1391): samböndin voru 741 (732 á bls. 21) og 18 kallmerki skiluðu dagbók; á bls. 10 og 21 segir að gögn hafi borist fyrir 16.")
swap("2025-c39-04", "TF útileikar ÍRA 2025", "summary", "42.425", "42.435")
note("2025-c39-04", "TF útileikar ÍRA 2025", "(V-1518): TF3EK fékk 42.435 stig; 42.425 er prentvilla.")
swap("2022-c36-04.part1", "IARU HF Championship keppnin 2022", "notes", " Fjöldi sambanda TF3HQ er ýmist sagður 162 eða 65, sjá review.", "")
note("2022-c36-04.part1", "IARU HF Championship keppnin 2022", "(V-1204): sambönd TF3HQ voru 162; 65 á bls. 17 er rangt.")
T = "WAE RTTY keppnin 2022, úrslit"
swap("2023-c37-02", T, "notes", "Sæti og stig TF3PPN stangast á við hin sætin.", "")
note("2023-c37-02", T, "(V-1257): sæti og stig eru rétt; þátttakan var í mismunandi keppnisflokkum.")

# --- confirmations and misprints, notes only -----------------------------------------------------------------
put("2020-c34-03.part2", "DXCC á 70 dögum", "callsigns", lambda c: c + ["4S7AB"])
note("2020-c34-03.part2", "DXCC á 70 dögum", "(V-993): 4S7AB vantar í prentaða listann. (4S7 er Srí Lanka, en talningin í blaðinu stemmir ekki í Evrópulistanum.)")
for f, t, x in (
    ("1998-c16-01", "Fundargerðir stjórnarfunda", "(V-158): „Beacon Coordinator“ er Ársæll Óskarsson, TF3AO (þá TF3AOT), og sinnir því enn 2026."),
    ("1998-c16-02", "Fundargerðir stjórnarfunda", "(V-166): endurvarpanefndin starfaði óformlega."),
    ("2000-c18-05", "Fundargerðir stjórnarfunda", "(V-243): nefndin undirbjó fundinn sem haldinn var í Borgarnesi 2005."),
    ("2005-c23-01", "Eggert Steinsen TF3AS nýr heiðursfélagi Í.R.A.", "(V-347): stjórnarfundurinn var 4. janúar 2005, ekki 3. janúar."),
    ("2007-c25-01", "Þankastrik", "(V-416): nr. 12 á listanum gekk úr skaftinu; 18 tæki voru pöntuð."),
    ("2010-c28-03", "Frá „pile-up“ keppni á aðalfundi ÍRA", "(V-538): TF3KB stóð sig best í heild en TF2JB best í viðtöku kallmerkja á SSB."),
    ("2010-c28-04", "Félagsaðstaðan; yfirlit yfir framkvæmdir", "(V-554): Markus-stólarnir voru keyptir 18. ágúst og fluttir í Skeljanes 19. ágúst; ljósritunarvélin var flutt úr kjallaranum 7. ágúst og tengd daginn eftir."),
    ("2012-c30-03", "Aðalfundur Í.R.A. 2012 – fundargerð", "(V-681): tillaga TF3BJ um 23. grein var felld með 11 atkvæðum gegn 4."),
    ("2018-c32-02.part1", "Alþjóðleg hnitakeppni ARRL", "(V-779): sæti TF3DC, 10.599, er rétt."),
    ("2019-c33-01.part1", "Erindi Jóns TF3LM", "(V-833): prófaðar voru 10 handstöðvar og 2 bílstöðvar; talan 19 er prentvilla."),
    ("2019-c33-02", "ARRL Grid Chase 2018", "(V-869): TF3IRA varð í 6412. sæti; 5412 er prentvilla."),
    ("2019-c33-02", "Hver er á myndinni?", "(V-877): aldrei voru borin kennsl á manninn."),
    ("2019-c33-03", "QSL kort TF3SF frá 1948–1951", "(V-890): listinn á bls. 22 er réttur, þ.e. þrjú AM kort og eitt þeirra (XE2NV) á 20 metrum."),
    ("2020-c34-01.part2", "TF útileikarnir 2019", "(V-936): skráð sambönd voru 127; 124 er prentvilla."),
    ("2020-c34-03.part1", "Páskaleikarnir 2020: kynning, leiðbeiningar og lok", "(V-981): 15 stöðvar tóku þátt en 16 voru skráðar."),
    ("2021-c35-02.part1", "Frá formanni...", "(V-1057): TF3DX varð formaður prófnefndar 1973; fyrsta nýliðaprófið var haldið 1972."),
    ("2021-c35-02.part2", "Aðalfundur ÍRA 2021", "(V-1077): 168 greiddu félagsgjald fyrir 2020; það síðasta barst eftir áramót og er því ekki í ársreikningnum (167)."),
    ("2021-c35-03", "2. fundur í stjórn ÍRA starfsárið 2021/22", "(V-1107): fundurinn var boðaður kl. 18:00 og hófst kl. 18:13."),
    ("2021-c35-04.part1", "IK0PUL í Skeljanesi", "(V-1118): 17. ágúst var þriðjudagur; „mánudaginn“ er prentvilla."),
    ("2021-c35-04.part2", "Fundur nr. 4 í stjórn ÍRA 31. ágúst 2021", "(V-1137): fundarsetningu seinkaði til kl. 18:50 vegna myndatöku."),
    ("2022-c36-02", "Fundur nr. 7 í stjórn ÍRA, 18. janúar 2022", "(V-1174): 162 félagsgjöld voru greidd fyrir áramót en alls 170, sbr. fundargerð aðalfundar."),
    ("2022-c36-03.part1", "CQ WW DX SSB keppnin 2021; úrslit", "(V-1179): sætistölur TF8KY víxluðust; rétt er 145. sæti í Evrópu og 148. í heiminum."),
    ("2022-c36-04.part2", "Íslenskir radíóamatörar; starfstímabilið 2022/23", "(V-1225): næsti fundur átti að vera 22. september, ekki 18."),
    ("2023-c37-02", "Þættir í þróun amatörradíós", "(V-1266): W1RU kom til landsins 1972."),
    ("2023-c37-03.part2", "Heimsókn til Erlings Guðnasonar, TF3E", "(V-1295): Stefán Sæmundsson er ekki TF3SE heldur alnafni."),
    ("2024-c38-02.part2", "QRZ? — Hver kallar á mig?", "(V-1372): RF-KIT gleymdist í töflunni yfir magnara."),
    ("2024-c38-03", "Frá formanni...", "(V-1379): viðvera TF3CW var 24 klst.; 27 er prentvilla."),
    ("2024-c38-04", "Sumarleikar ÍRA 2024", "(V-1411): stöðin í 21. sæti skilaði ekki dagbók og er því ekki í töflunni."),
    ("2025-c39-01", "Bilun í rótor við 4 staka Yagi loftnetið", "(V-1424): rætt var við TF2LL sunnudaginn 13. október; „mánudaginn“ er prentvilla."),
    ("2025-c39-01", "DX skilyrði á 6 metrum á árinu 2024", "(V-1432): fjarlægðirnar í textanum eru ónákvæmar og ber ekki saman við töfluna."),
    ("2025-c39-01", "Fundargerð stjórnarfundar nr. 5 starfsárið 2024/25", "(V-1437): 31 félagsmaður átti efni í 4. tbl. 2024 þegar allt er talið, t.d. ljósmyndir."),
    ("2025-c39-03.part1", "Opnanir á 50 MHz", "(V-1481): 6. júní var föstudagur; „laugardaginn“ er prentvilla."),
    ("2026-c40-01.part1", "Viðgerð á stóra turninum", "(V-1533): 18. september er rétt; 13. september á bls. 55 er prentvilla."),
    ("2026-c40-02.part1", "TF5B var með 23.073 QSO", "(V-1568): 23.073 er rétt."),
):
    note(f, t, x)

# --- aliases -----------------------------------------------------------------------------------------------
ap = R / "data/aliases.json"; at = ap.read_text()
old = '"calls": ["TF5SJ", "LA0BX", "SA4BTD"], "src": "V-254, V-270; V-619"'
if at.count(old) != 1: stop("aliases: Sigfús Jónsson")
at = at.replace(old, '"calls": ["TF5SJ", "LA0BX", "SA4BTD", "LA5SJ"], "src": "V-254, V-270; V-619; V-176 (TF3JB: LA5SJ)"')
json.loads(at)

# --- registry ----------------------------------------------------------------------------------------------
ans, cur = {}, None
for l in (R / f"data/svor/{DAY}-TF3JB.txt").read_text().splitlines():
    m = re.match(r"(V-\d+)(?: \([^)]*\))?(?: \[[^\]]*\])?: (.*)", l)
    if m: cur = m[1]; ans[cur] = m[2]
    elif cur and l.strip(): ans[cur] += " / " + l.strip()
rp = R / "data/review.json"; reg = json.load(open(rp)); by = {v["id"]: v for v in reg["items"].values()}
norm = lambda s: re.sub(r"[\s/]+", " ", s).strip()
done, left, same, diff = [], [], [], []
for i, a in ans.items():
    a = "Veit ekki." if a == "Veit ekki. Veit ekki." else a.replace("Rétt eins og skráð er. Rétt eins og skráð er.", "Rétt eins og skráð er.")
    v = by[i]
    if "14.12.2026" in v.get("svar_frá", "") and "TF3JB" in v["svar_frá"]:
        (same if norm(v["svar"]) == norm(a) else diff).append(i); continue
    if v["status"] != "opið": stop(f"review: {i} already closed")
    keep = i in KEEP_OPEN or a.endswith("Veit ekki.")
    v.update(svar=a, svarað=DAY, svar_frá=FROM, status="opið" if keep else "leyst")
    (left if keep else done).append(i)
if diff: stop(f"review: repeated answers differ: {diff}")

for f, t in raw.items():
    json.loads(t)
if "--write" in sys.argv:
    for f, t in raw.items(): (A / f"{f}.json").write_text(t)
    ap.write_text(at)
    rp.write_text(json.dumps(reg, ensure_ascii=False, indent=1))
print("\n".join(log))
print(f"{len(ans)} answers: {len(same)} repeated from 14.12, {len(done)} resolved, {len(left)} answered but open: {left}")
print(f"{len(log)} edits in {len(raw)} files" + ("" if "--write" in sys.argv else " (dry run, nothing written)"))
