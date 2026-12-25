#!/usr/bin/env python3
"""One-off (run 2026-12-20, already applied): the Útvarpstíðindi 1946–1947 index entries (issue metadata + data/articles files).
Written from the transcriptions in ~/Work/utvarpstidindi-ira (made by Gemini from Tímarit.is scans) and
checked against the scans. Writes to the folder given as argument (default ./out): issues-ut.json and articles/*.json.
See sources/utvarpstidindi/HEIMILD.md."""
import json, sys
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "out")
(OUT / "articles").mkdir(parents=True, exist_ok=True)
MON = ["janúar", "febrúar", "mars", "apríl", "maí", "júní", "júlí", "ágúst", "september", "október", "nóvember", "desember"]
PROV = ("Þáttur Í.R.A. í Útvarpstíðindum, áður en CQ TF kom til. Síðurnar eru á Tímarit.is; uppskrift þeirra gerði "
        "Gemini (gervigreind) fyrir TF5NN 19.12.2026 og Claude bar hana saman við skannaðar síður við skráningu.")

# (id, volume, issue, date, printed ÍRA pages, Tímarit.is page id of the first of those pages)
ISSUES = [
    ("1946-u9-15", 9, 15, "1946-09-09", [346, 347, 350, 351], 5214040),
    ("1946-u9-17", 9, 17, "1946-10-07", [388, 389, 394, 395, 396], 5214082),
    ("1946-u9-18", 9, 18, "1946-10-21", [418, 419, 420], 5214112),
    ("1946-u9-19", 9, 19, "1946-11-04", [444, 445], 5214138),
    ("1946-u9-20", 9, 20, "1946-11-18", [472, 473], 5214166),
    ("1947-u10-01", 10, 1, "1947-01-20", [9, 10, 11], 5214231),
    ("1947-u10-02", 10, 2, "1947-02-03", [35], 5214257),
    ("1947-u10-04", 10, 4, "1947-03-10", [81, 82, 83], 5214303),
    ("1947-u10-05", 10, 5, "1947-03-24", [116, 117, 119], 5214338),
    ("1947-u10-06", 10, 6, "1947-04-07", [139, 140, 141], 5214361),
    ("1947-u10-08", 10, 8, "1947-05-05", [176, 177], 5214398),
    ("1947-u10-09", 10, 9, "1947-05-19", [200, 201], 5214422),
]


def ranges(pp):
    out, s = [], pp[0]
    for a, b in zip(pp, pp[1:] + [None]):
        if b != a + 1:
            out.append(f"{s}–{a}" if s != a else f"{s}"); s = b
    return ", ".join(out)


issues = []
for iid, vol, no, date, pp, pid in ISSUES:
    y, m, d = map(int, date.split("-"))
    issues.append({
        "id": iid, "label": f"Útvarpstíðindi – {vol}. árg. {y}, {no}. tbl", "series": "Útvarpstíðindi",
        "volume": vol, "year": y, "issue": no, "url": f"https://timarit.is/page/{pid}",
        "pdf_file": None, "pdf_pages": None, "text_chars": None, "empty_pages": [],
        "source": "utvarpstidindi", "date": date, "page_range": [pp[0], pp[-1]], "ira_pages": pp,
        "timarit_first": [pp[0], pid],
        "provenance": PROV,
    })
json.dump(issues, open(OUT / "issues-ut.json", "w"), ensure_ascii=False, indent=1)
META = {i["id"]: i for i in issues}


def P(name, call=None): return {"name": name, "callsign": call}
def A(name, call=None, role="höfundur"): return {"name": name, "callsign": call, "role": role}
def T(term, variants, en, kind, meaning, quote, page, check=False):
    return {"term": term, "variants": variants, "en": en, "kind": kind, "meaning": meaning, "quote": quote,
            "page": page, "check": check}
def O(name, role, text, year, page, source="aðalfundur", call=None, year_end=None):
    return {"name": name, "callsign": call, "role": role, "role_text": text, "year": year, "year_end": year_end,
            "source": source, "page": page}
def R(page, kind, text): return {"page": page, "kind": kind, "text": text}
def ART(title, typ, summary, ps, pe, authors=(), mentioned=(), calls=(), tags=(), inferred=False, conf="high", notes=""):
    calls = list(dict.fromkeys(list(calls) + [p["callsign"] for p in list(authors) + list(mentioned) if p["callsign"]]))
    return {"title": title, "title_inferred": inferred, "type": typ, "summary": summary, "authors": list(authors),
            "mentioned": list(mentioned), "callsigns": calls, "tags": list(tags), "pdf_page_start": ps,
            "pdf_page_end": pe, "printed_page_start": ps, "confidence": conf, "notes": notes}


def write(iid, arts, terms=(), officials=(), review=(), editors=(), note=""):
    m = META[iid]
    y, mo, d = map(int, m["date"].split("-"))
    doc = {"issue": iid, "pages": m["page_range"],
           "issue_meta": {"date_text": f"{m['volume']}. árg., {m['issue']}. tbl., {d}. {MON[mo - 1]} {y}", "month": mo,
                          "editors": list(editors), "note": note},
           "officials": list(officials), "review": list(review), "terms": list(terms), "articles": arts}
    (OUT / "articles" / f"{iid}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")


EINAR = P("Einar Pálsson")
EP_NOTE = "Undirritað „E. P.“; Einar Pálsson var formaður félagsins (sbr. 15. tbl. 1946)."

# ---------- 1946-u9-15 ----------
write("1946-u9-15", [
    ART("Íslenzkir útvarpsáhugamenn stofna með sér félag", "félagsstarf",
        "Grein Einars Pálssonar símaverkfræðings, formanns nýstofnaðs Félags radíóamatöra, rituð að beiðni ritstjóra "
        "Útvarpstíðinda. Rakin saga radíóamatöra frá Marconi, tilraunir Friðbjörns Aðalsteinssonar og Þorsteins Gíslasonar á "
        "Seyðisfirði 1913 og stefnuskrá félagsins; stofnfélagar voru 140 og 30 bættust við á hálfum mánuði.",
        346, 351, authors=[A("Einar Pálsson")],
        mentioned=[P("Friðbjörn Aðalsteinsson"), P("Þorsteinn Gíslason"), P("Marconi")],
        tags=["stofnun ÍRA", "saga", "Seyðisfjörður", "IARU", "leyfismál"],
        notes="Greinin er á bls. 346–347 og 350–351 (bls. 348–349 eru annað efni). Inngangur ritstjóra Útvarpstíðinda fylgir. Mynd af Einari á bls. 347."),
], officials=[O("Einar Pálsson", "formaður", "formaður", 1946, 346, source="grein")],
   terms=[
    T("radioamatör", ["radio-amatör", "radíóamatör"], ["radio amateur"], "tökuorð",
      "Áhugamaður um radíófjarskipti sem gerir tilraunir með eigin sendi- og viðtæki; þýtt sem næst „útvarpsáhugamaður“.",
      "en radioamatör þýðir sem næst útvarpsáhugamaður", 346),
    T("útvarpsáhugamaður", [], ["radio amateur"], "annað",
      "Íslensk þýðing á orðinu radioamatör, notuð þegar félagið var stofnað 1946.",
      "Íslenzkir ÚTVARPSÁHUGAMENN stofna með sér félag", 346),
    T("radioáhugamaður", ["radio-áhugamaður"], ["radio amateur", "radio enthusiast"], "annað",
      "Maður sem hefur áhuga á radíótækni og fjarskiptum; annað heiti á radíóamatör.",
      "Hér á landi hefur það opinbera, því miður, litið starfsemi radioáhugamanna óhýru auga", 347),
    T("stuttbylgja", ["stuttbylgjur"], ["short wave"], "tækniorð",
      "Radíóbylgjur undir um 200 metrum að lengd (yfir um 1,5 MHz), sem amatörar tóku fyrstir að nota til langdrægra sambanda.",
      "Það var vegna tilrauna amatöranna, að kostir stuttbylgnanna urðu svo fljótt þekktir", 347),
    T("bylgjusvið", [], ["frequency band", "wave band"], "tækniorð",
      "Afmarkað svið bylgjulengda (tíðna) sem tiltekinni notkun er úthlutað.",
      "Yfirvöldin gátu ekki hugsað sér þá í friði á bylgjusviðum", 346),
    T("radiotækni", ["radíótækni"], ["radio engineering", "radio technology"], "tækniorð",
      "Tækni og fræði sem snúa að radíósendum, viðtækjum og fjarskiptum.",
      "eitt af aðalskilyrðunum fyrir því, að geta orðið dugandi í radiotækni", 347),
    T("radioviðskipti", ["radíóviðskipti"], ["radio communication"], "tækniorð",
      "Fjarskipti um radíó milli stöðva, t.d. milli amatöra.",
      "að auka þekkingu félagsmanna á radiotækni og radioviðskiptum", 350, check=True),
    T("radiomaður", ["radiomenn"], ["radio man", "radio engineer"], "annað",
      "Maður sem starfar við eða fæst við radíótækni.",
      "Það mun vera álit flestra radiomanna", 347),
    T("dundur", [], [], "slangur",
      "Haft hér í gæsalöppum um fikt og tilraunir áhugamanna við radíótæki.",
      "síðan hafa alltaf fengizt við þetta „dundur“ áhugamenn", 347, check=True),
    T("Alþjóðasamband radioamatöra", ["The International Amateur Radio Union", "IARU"], ["International Amateur Radio Union"], "stofnun",
      "Alþjóðasamtök landsfélaga radíóamatöra (IARU), stofnuð 1925.",
      "Alþjóðasamband radioamatöra (The International Amateur Radio Union) sem stofnað var til þess að sameina félög radioamatöra", 350),
    T("Íslenzkir Radioamatörar", ["Íslenzkir radioamatörar", "Félag radio-amatöra"], ["Icelandic Radio Amateurs", "ÍRA"], "stofnun",
      "Félag íslenskra radíóamatöra (ÍRA), stofnað 1946.",
      "nú, þegar félagið „Íslenzkir Radioamatörar“ er stofnað, er kominn aðili, sem gætir hagsmuna þeirra", 350),
], note="Fyrsta efnið um félagið í Útvarpstíðindum: ritstjórar blaðsins bjóða félaginu tvær síður í hverju blaði.")

# ---------- 1946-u9-17 ----------
write("1946-u9-17", [
    ART("Nýr þáttur: greinaflokkur Félags radioamatöra", "tilkynning",
        "Ritstjóri Útvarpstíðinda kynnir nýjan þátt Félags radíóamatöra í blaðinu; félagið fái sem svarar einni síðu í hverju hefti fyrst um sinn.",
        388, 388, tags=["Útvarpstíðindi", "ÍRA"], inferred=True,
        notes="Undirritað „V. S. V.“ (ritstjóri Útvarpstíðinda); höfundur ekki skráður."),
    ART("Frá íslenzkum radioamatörum", "félagsstarf",
        "Fyrsti félagspistill radíóamatöra í Útvarpstíðindum: stjórnin sér um efnið þar til ritstjóri verður kosinn á aðalfundi. "
        "Póst- og símamálastjórnin hefur tekið leyfismálinu vel og aflar reglna erlendis frá; enginn má fara í loftið fyrr en leyfi fæst.",
        394, 395, tags=["leyfismál", "Póst- og símamálastjórn", "ÍRA", "ólöglegar sendingar"],
        notes="Skopmynd á bls. 394: „Þegar amatörinn stalst í loftið“."),
    ART("Alþjóðamál radioamatöra", "námskeið",
        "Skýrt hvernig amatörar nota skammstafanir í morsviðskiptum, með dæmi um heila setningu á mæltu máli og sömu skilaboð "
        "á skammstöfunum (GE OM, RST 459, QRM, PSE QRK). Boðað að helstu reglur og skammstafanir verði birtar síðar.",
        395, 395, authors=[A("Einar Pálsson")], tags=["skammstafanir", "Q-kóðar", "CW", "morse"], notes=EP_NOTE),
    ART("DX: Fréttir frá „O.Z.“", "reglur",
        "Fyrstu fréttirnar sem danska félagið E.D.R. sendir íslenska félaginu: danskir amatörar fá 20 m og 40 m böndin að hluta, "
        "80 m eru enn bönnuð, hámarksorka hækkuð í 50 W á plötu og hreyfanlegar stöðvar leyfðar á 5 m (t.d. til refaveiða).",
        395, 395, authors=[A(None, "OZ5MK")], tags=["Danmörk", "EDR", "tíðnisvið", "refaveiðar", "DX"]),
    ART("Bréf", "félagsstarf",
        "Formaður þakkar bréf utan af landi frá mönnum sem vilja ganga í félagið og segir inntökuskilyrðið fyrst og fremst áhuga "
        "á radíótækni. Skýrðar skammstafanirnar OM og „vy es 88“.",
        396, 396, tags=["inntaka", "skammstafanir", "OM"],
        notes="Undirritað „Form.“ (formaður félagsins, þá Einar Pálsson); höfundur ekki skráður."),
], terms=[
    T("Félag radioamatöra", ["Félag radíóamatöra"], ["Radio Amateurs' Society"], "stofnun",
      "Heiti á félagi íslenskra radíóamatöra (ÍRA) og þætti þess í Útvarpstíðindum 1946–1947.",
      "Í þessu blaði hefst nýr þáttur, greinaflokkur Félags radioamatöra.", 388),
    T("fara í loftið", ["í loftið"], ["go on the air"], "slangur",
      "Byrja að senda út á sendistöð.",
      "Þar til að leyfi er fengið, má enginn „fara í loftið“.", 394),
    T("CQ'ari", [], [], "slangur",
      "Sá sem kallar CQ (almennt kall), hér um mann sem sendir án leyfis.",
      "það þarf ekki nema einn ólöglegan „CQ'ara“ í loftið", 394, check=True),
    T("OM", ["old man", "OM's"], ["old man"], "skammstöfun",
      "„Old man“: ávarp radíóamatöra hver til annars; þýtt sem „gamli skeggur“.",
      "OM eða „old man“ er skammstöfun, sem þýðir „radioamatör“ eða „gamli skeggur“.", 396),
    T("gamli skeggur", [], ["old man"], "slangur",
      "Íslensk þýðing á OM, ávarpi radíóamatöra.",
      "Gott kvöld, „gamli skeggur“, merki þín eru sæmilega læsileg", 395),
    T("73", ["vy 73"], ["best regards"], "skammstöfun",
      "Kveðja radíóamatöra („beztu kveðjur“); „vy 73“ = mjög góðar kveðjur.",
      "vy 73 es 88.", 396),
    T("88", ["vy es 88"], ["love and kisses"], "skammstöfun",
      "Kveðja radíóamatöra: ást og kossar.",
      "„vy es 88“, sem þýðir „beztu kveðjur, ást og kossar“", 396),
    T("RST", [], ["readability, strength, tone"], "skammstöfun",
      "Einkunnakerfi fyrir merki: læsileiki (1–5), styrkur (1–9) og tónn (1–9).",
      "GE OM — UR SIGS ERE RST 459 — SUM QRM", 395),
    T("QRM", [], ["man-made interference"], "skammstöfun",
      "Q-kóði: truflanir frá öðrum stöðvum.",
      "GE OM — UR SIGS ERE RST 459 — SUM QRM", 395),
    T("QRK", [], ["readability"], "skammstöfun",
      "Q-kóði: læsileiki merkja; „PSE QRK“ = segðu mér hvernig þú heyrir í mér.",
      "ANT ½ WL VF — PSE QRK — K.", 395),
    T("alþjóðamál radioamatöra", ["amatörmálið"], ["amateur radio jargon"], "slangur",
      "Skammstafanir og stutt orðfæri sem radíóamatörar nota sín á milli óháð tungumáli.",
      "Alþjóðamál radioamatöra", 395),
    T("sveifluvaki", ["sveifluvaka"], ["oscillator"], "tækniorð",
      "Rásin í sendi sem býr til hátíðnisveifluna.",
      "Sendirinn minn er krystalstýrður sveifluvaki með magnara, orka 10 watt.", 395),
    T("krystalstýrður", [], ["crystal-controlled"], "tækniorð",
      "Um sendi sem fær stöðuga tíðni frá kvartskristalli.",
      "Sendirinn minn er krystalstýrður sveifluvaki með magnara", 395),
    T("spennufæddur", ["spennufætt"], ["voltage-fed"], "tækniorð",
      "Um loftnet sem er fætt í spennuhámarki (t.d. í enda hálfbylgjuloftnets).",
      "Loftnetið er hálf bylgjulengd, spennufætt.", 395, check=True),
    T("morsmerki", ["morsemerki"], ["Morse code signal"], "tækniorð",
      "Merki morsestafrófsins, send með stuttum og löngum tónum.",
      "Skammstafanir eru nauðsynlegar þegar viðskiptin fara fram með morsmerkjum", 395),
    T("band", ["böndin"], ["band"], "tökuorð",
      "Tíðnisvið sem amatörum er úthlutað, t.d. 20 m bandið.",
      "hefur „OZ“ amatörum nú verið leyft að nota 20 m. og 40 m. „böndin“", 395),
    T("talstöð", [], ["phone station", "radiotelephone station"], "tækniorð",
      "Sendistöð fyrir tal (ekki morse).",
      "Talstöðvar eru leyfðar á þessum tíðnum", 395),
    T("plata", ["plötu"], ["plate", "anode"], "tækniorð",
      "Forskaut í rafeindalampa; „orka inn á plötu“ = aflið sem lokastigið fær.",
      "Hámarks orka má nú vera 50 watt inn á plötu", 395),
    T("hreyfanleg stöð", [], ["mobile station"], "tækniorð",
      "Sendistöð í farartæki eða á ferð.",
      "eru hreyfanlegar (mobile) stöðvar leyfðar í 5 metra „bandinu“", 395),
    T("refaveiðar", ["Rævejagt"], ["fox hunting", "radio direction finding"], "slangur",
      "Leikur þar sem leitað er að földum sendi með miðunartækjum.",
      "t. d. refaveiðar (Rævejagt), en þar er mjög vinsæll leikur hér", 395),
    T("E. D. R.", ["Experimenterende Danske Radioamatörer"], ["EDR"], "stofnun",
      "Experimenterende Danske Radioamatører, landsfélag danskra radíóamatöra.",
      "E. D. R. (Experimenterende Danske Radioamatörer) leyfir sér hér með að senda félaginu", 395),
    T("DX", [], ["DX", "long distance"], "skammstöfun",
      "Fjarlæg sambönd og fréttir af fjarlægum stöðvum; hér fyrirsögn fréttadálks.",
      "DX.", 395),
], review=[
    R(395, "óvíst", "„Alþjóðamál radioamatöra“ er undirritað „E. P.“ og skráð á Einar Pálsson, formann félagsins; nafnið kemur ekki fram í blaðinu sjálfu."),
])

# ---------- 1946-u9-18 ----------
write("1946-u9-18", [
    ART("Morse kunnátta eða ekki", "námskeið",
        "Skýrt hvers vegna morsekunnátta er skilyrði fyrir sendileyfi (alþjóðareglur krefjast að amatör geti starfað sem "
        "loftskeytamaður) og ráðlagt byrjendum að byrja á morsestöð. Morsestafrófið birt í töflu.",
        418, 419, authors=[A("Einar Pálsson")], tags=["morse", "CW", "próf", "leyfismál"],
        notes=EP_NOTE + " Tafla með morsestafrófi á bls. 419; mynd á bls. 418."),
    ART("Bréf: félagsmaður heimsótti erlend amatörfélög", "félagsstarf",
        "Félagsmaður í Í.R.A. er kominn heim úr ferð um Bretland, Danmörku og Noreg þar sem hann heimsótti félög radíóamatöra; "
        "þau hafa sent stjórninni lög sín og upplýsingar og hlakka til sambands við TF. Sóknarprestur hefur sótt um inngöngu.",
        419, 420, tags=["erlend félög", "Noregur", "Danmörk", "Bretland", "inntaka"], inferred=True,
        notes="Fyrirsögnin er aðeins „Bréf“; félagsmaðurinn er ekki nafngreindur."),
], terms=[
    T("morse", ["morse-stafróf", "morsekunnátta", "morse-merki"], ["Morse code"], "tækniorð",
      "Morsestafrófið og fjarskipti með því (CW).",
      "Hér fer á eftir morse-stafrófið og ýmis merki, sem notuð eru í loftskeytaviðskiptum.", 419),
    T("leyfisbréf", [], ["licence"], "tækniorð",
      "Skriflegt leyfi yfirvalda til að reka sendistöð áhugamanns.",
      "til þess að fá leyfisbréf fyrir sendistöð", 418),
    T("loftskeytamaður", [], ["radio operator", "wireless operator"], "tækniorð",
      "Fagmaður sem annast loftskeytaviðskipti, t.d. á skipum.",
      "skuli vera fær um að starfa við hana eins og loftskeytamaður", 418),
    T("morsestöð", ["morse-stöð"], ["CW station"], "tækniorð",
      "Sendistöð sem aðeins sendir morse.",
      "ráðlegt er fyrir byrjanda að láta sér nægja morse-stöð", 418),
    T("tal", [], ["phone", "voice"], "tækniorð",
      "Talviðskipti (með talstöð), andstætt morse.",
      "Á „tali“ (þ. e. a. s. með talstöð) er nauðsynlegt að vera fær í ensku", 418),
    T("loftskeytaviðskipti", [], ["radio communication"], "tækniorð",
      "Fjarskipti með loftskeytum (radíó), einkum morse.",
      "ýmis merki, sem notuð eru í loftskeytaviðskiptum", 419),
    T("Hp cu agn", [], ["hope to see you again"], "skammstöfun",
      "Morsekveðja: vona að heyra í þér aftur.",
      "Hp cu agn OM!", 419),
    T("Í.R.A.", ["Í. R. A.", "I R A"], ["IRA"], "stofnun",
      "Skammstöfun Íslenzkra radioamatöra.",
      "Einn af meðlimum „Í.R.A.“ er nýkominn heim úr ferð um Bretlandseyjar", 419),
    T("TF", [], ["TF (Iceland prefix)"], "skammstöfun",
      "Forskeyti íslenskra kallmerkja; hér haft um Ísland í fjarskiptum.",
      "að fá tækifæri til þess að hafa samband við T F (Ísland)", 420),
])

# ---------- 1946-u9-19 ----------
write("1946-u9-19", [
    ART("Ég hitti einn vin úr loftinu", "frásögn",
        "Höfundur segir frá heimsókn til Leifs Engebretsens, LA7R, í Osló, sem hann kynntist þegar stjórn norska "
        "radíóamatörfélagsins tók á móti honum; Leif nær sambandi við Austur-Indíur og vantar aðeins Ástralíu í WAC.",
        444, 445, authors=[A("6H6")], mentioned=[P("Leif Engebretsen", "LA7R")],
        tags=["Noregur", "NRRL", "DX", "WAC", "heimsókn"],
        notes="Undirritað „6H6“ (dulnefni, heiti á útvarpslampa)."),
    ART("Ný amatörtæki", "tækni",
        "Sagt frá tilbúinni byrjendastöð sem Hallicrafters setur á markað: 10 W krystalstýrður sendir fyrir 3,5–28 Mc, "
        "6 lampa viðtæki frá 540 kc/s til 32 Mc, lykill, heyrnartól og loftnetsefni; áætlað verð um 100 dollarar.",
        445, 445, tags=["Hallicrafters", "sendir", "viðtæki", "tæki"]),
], terms=[
    T("WAC", [], ["Worked All Continents"], "skammstöfun",
      "Viðurkenning fyrir sambönd við allar heimsálfur (Worked All Continents).",
      "sagðist nú bara vanta Ástralíu í WAC þetta kvöld", 444),
    T("sendistöð", [], ["transmitter", "transmitting station"], "tækniorð",
      "Sendir ásamt búnaði; stöð radíóamatörs.",
      "Hann þrýsti á hnapp á vel gerðri, stórri sendistöð", 444),
    T("móttakari", [], ["receiver"], "tækniorð",
      "Viðtæki, tæki til að taka á móti radíómerkjum.",
      "ók sér dálítið óþolinmóðlega í stólnum og slökkti síðan á móttakaranum", 444),
    T("í loftinu", [], ["on the air"], "slangur",
      "Í fjarskiptasambandi; félagar „í loftinu“ eru þeir sem maður hefur samband við um radíó.",
      "leita nýrra félaga „í loftinu“", 444),
    T("skilyrði", [], ["propagation conditions"], "tækniorð",
      "Útbreiðsluskilyrði radíóbylgna.",
      "„Það eru að verða ómöguleg skilyrði“, sagði hann og stóð upp.", 445),
    T("sendileyfi", [], ["transmitting licence"], "tækniorð",
      "Leyfi til að senda út á amatörstöð.",
      "Þegar íslenzkir radio-amatörar fá sitt langþráða „sendileyfi“", 445),
    T("heimatilbúinn", [], ["home-made", "homebrew"], "slangur",
      "Um tæki sem amatörinn smíðar sjálfur.",
      "sérstök ánægja er samt í því fólgin að senda á „heimatilbúnu“ stöðvarnar", 445),
    T("lampi", ["lampa"], ["valve", "vacuum tube"], "tækniorð",
      "Rafeindalampi; viðtæki er talið eftir fjölda lampa.",
      "Viðtækið hefur fjögur bylgjusvið, sem ná frá 540 kc/s í 32 mc., og er 6 lampa.", 445),
    T("mc", ["Mc"], ["megacycles", "MHz"], "skammstöfun",
      "Megacycles (megarið á sekúndu) = MHz.",
      "sendir, sem getur unnið á 3, 5, 7, 14, 21 og 28 mc.", 445),
    T("kc/s", [], ["kilocycles per second", "kHz"], "skammstöfun",
      "Kílócycles á sekúndu = kHz.",
      "sem ná frá 540 kc/s í 32 mc.", 445),
    T("Norska Radíóamatörfélagið", [], ["Norwegian Radio Relay League", "NRRL"], "stofnun",
      "Landsfélag norskra radíóamatöra (NRRL).",
      "þegar þeir fimm félagar úr stjórn Norska Radíóamatörfélaginu tóku á móti mér", 444, check=True),
], review=[
    R(444, "óvíst", "Greinin „Ég hitti einn vin úr loftinu“ er undirrituð „6H6“ (heiti á útvarpslampa). Hver skrifaði hana? Líklega sami félagsmaður og heimsótti félögin í Bretlandi, Danmörku og Noregi (sbr. 18. tbl. 1946)."),
])

# ---------- 1946-u9-20 ----------
write("1946-u9-20", [
    ART("Radioamatörar og fleira", "annað",
        "Lesendabréf í „Röddum hlustenda“: H. A. segist hlakka til að heyra meira frá radíóamatörum og segir vanta íslenskar bækur um áhugamál þeirra; ræðir líka útvarpsefni og stálbandið.",
        472, 472, authors=[A("H. A.")], tags=["lesendabréf", "Útvarpstíðindi", "bækur"],
        notes="Hluti af dálkinum „Raddir hlustenda“; mest af bréfinu fjallar um útvarpsdagskrána."),
], terms=[
    T("stálband", [], ["steel tape", "wire recording"], "tækniorð",
      "Upptökuband úr stáli sem útvarpið notaði til að taka upp og senda efni.",
      "Ég vildi gjarnan að stálbandið reyndist vel", 472, check=True),
    T("lofttruflanir", [], ["static", "atmospherics"], "tækniorð",
      "Truflanir í viðtöku af völdum rafmagns í lofthjúpnum.",
      "höfum við kennt bandinu en ekki lofttruflunum um", 472),
])

# ---------- 1947-u10-01 ----------
BOARD = [
    O("Einar Pálsson", "formaður", "formaður", 1946, 10),
    O("Eiríkur Hagan", "meðstjórnandi", "meðstjórnandi (kosinn til tveggja ára)", 1946, 10),
    O("Jón Sigurðsson", "meðstjórnandi", "meðstjórnandi (kosinn til tveggja ára)", 1946, 10),
    O("Stefán Björnsson", "meðstjórnandi", "meðstjórnandi (kosinn til tveggja ára)", 1946, 10),
    O("Ingólfur Matthíasson", "meðstjórnandi", "meðstjórnandi (kosinn til eins árs)", 1946, 10),
    O("Jóhann Gíslason", "meðstjórnandi", "meðstjórnandi (kosinn til eins árs)", 1946, 10),
    O("Magnús Jóhannesson", "meðstjórnandi", "meðstjórnandi (kosinn til eins árs)", 1946, 10),
    O("Ólafur Þorsteinsson", "endurskoðandi", "endurskoðandi", 1946, 10),
    O("Árni Sigurðsson", "endurskoðandi", "endurskoðandi", 1946, 10),
    O("Bogi Þorsteinsson", "endurskoðandi", "endurskoðandi til vara", 1946, 10),
    O("Sigurður Halldórsson", "ritstjóri", "ritstjóri síðu félagsins í Útvarpstíðindum", 1946, 10),
] + [O(n, "annað", "ritnefnd", 1946, 10) for n in
     ["Bogi Þorsteinsson", "Ragnar Guðmundsson", "Árni Egilsson", "Árni Sigurðsson", "Sigurður Einarsson"]] \
  + [O(n, "annað", "nefnd um hlustaraamatöra", 1946, 10) for n in
     ["Ásgeir Magnússon", "Magnús Blöndal", "Jón Magnússon", "Þorkell Gunnarsson", "Sverrir Bergmann"]] \
  + [O(n, "annað", "fræðslunefnd", 1946, 10) for n in
     ["Ingólfur Matthíasson", "Sigurður Þorkelsson", "Magnús Magnússon", "Guðjón Tómasson", "Jón Magnússon"]]
board_people = list(dict.fromkeys(o["name"] for o in BOARD))
write("1947-u10-01", [
    ART("Lög fyrir félagið „Íslenzkir radioamatörar“", "félagsstarf",
        "Lög félagsins eins og aðalfundur 21. nóvember 1946 samþykkti þau (1.–12. gr.): heitið „Íslenzkir radioamatörar“ (Í.R.A.), "
        "deild í IARU og NRAU, tilgangur, stjórn (formaður og 6 meðstjórnendur), aðalfundur í október og félagsgjald 2 kr. á mánuði.",
        9, 10, tags=["lög ÍRA", "aðalfundur", "IARU", "NRAU", "stofnun ÍRA"],
        notes="Í upphafi er sagt frá skýrslu bráðabirgðastjórnar um viðræður við Póst- og símamálastjórn um sendileyfi."),
    ART("Stjórnarkosning og fleira", "félagsstarf",
        "Frá aðalfundinum 21. nóvember 1946: Einar Pálsson kosinn formaður með lófataki, sex meðstjórnendur, endurskoðendur, "
        "ritstjóri síðu félagsins (Sigurður Halldórsson), ritnefnd, nefnd um hlustaraamatöra og fræðslunefnd. "
        "Samþykktar árnaðaróskir til fyrstu amatöranna, Friðbjörns Aðalsteinssonar og Þorsteins Gíslasonar.",
        10, 11, mentioned=[P(n) for n in board_people] + [P("Friðbjörn Aðalsteinsson"), P("Þorsteinn Gíslason")],
        tags=["aðalfundur", "stjórn", "nefndir", "QSL", "ÍRA"],
        notes="Ritstjórinn biður lesendur um greinar og fyrirspurnir (Sigurður Halldórsson, Víðimel 35). „Ragnar Guðmundss.“ prentað stytt."),
], officials=BOARD, editors=[P("Sigurður Halldórsson")],
   note="Fyrsta skýrsla af aðalfundi félagsins (21. nóvember 1946), með lögum og stjórnarkjöri.",
   terms=[
    T("IARU", [], ["International Amateur Radio Union"], "stofnun",
      "Alþjóðasamband landsfélaga radíóamatöra.", "(Félagið er hin íslenzka deild í IARU og NRAU).", 9),
    T("NRAU", [], ["Nordic Radio Amateur Union"], "stofnun",
      "Samband landsfélaga radíóamatöra á Norðurlöndum.", "(Félagið er hin íslenzka deild í IARU og NRAU).", 9),
    T("radioáhugamaður", ["radio-áhugamaður"], ["radio amateur"], "annað",
      "Maður sem hefur áhuga á radíótækni og fjarskiptum.",
      "Allir íslenzkir radio-áhugamenn geta, að fengnu samþykki stjórnarinnar, gerzt meðlimir félagsins.", 9),
    T("Póst- og símamálastjórn", ["stjórn póst- og símamála"], ["Post and Telecommunications Administration"], "stofnun",
      "Stjórn póst- og símamála á Íslandi, sem veitti sendileyfi áhugamanna.",
      "Hafði hún skrifað og átt tal við Póst- og símamálastjórn um möguleika fyrir veitingu sendileyfa.", 9),
    T("sendileyfi", [], ["transmitting licence"], "tækniorð",
      "Leyfi til að senda út á amatörstöð.",
      "um möguleika fyrir veitingu sendileyfa", 9),
    T("hlustaraamatör", ["„hlustara“ amatör"], ["short-wave listener", "SWL"], "tækniorð",
      "Áhugamaður sem hlustar á amatörviðskipti án þess að senda.",
      "tillaga um að kjósa nefnd til að skipuleggja og leiðbeina „hlustara“ amatörum", 10),
    T("QSL kort", ["QSL-kort", "Q S L kort"], ["QSL card"], "skammstöfun",
      "Kort sem amatörar senda hvor öðrum til staðfestingar á sambandi.",
      "um afgreiðslu Q S L korta, merki félagsins, erlendan bréfritara o. fl.", 10),
    T("amatörsíða", ["amatörsíðan"], ["amateur page"], "annað",
      "Síða radíóamatöra í Útvarpstíðindum.",
      "Ritstjóri amatörsíðunnar skorar á lesendur", 11),
], review=[
    R(10, "óvíst", "Jón Sigurðsson, meðstjórnandi 1946: er hann sami maður og Jón Sigurðsson TF3JS (minningargrein segir TF3JS hafa gengið í félagið um 1964)? Hér er hann skráður án kallmerkis og ekki tengdur TF3JS."),
    R(10, "óvíst", "Ásgeir Magnússon í nefnd um hlustaraamatöra 1946: er hann sami maður og Ásgeir Magnússon TF3AB? Hér skráður án kallmerkis."),
    R(10, "óvíst", "Þorkell Gunnarsson í nefnd um hlustaraamatöra 1946: er hann sami maður og Þorkell Gunnarsson TF3AA? Hér skráður án kallmerkis."),
    R(10, "óvíst", "Magnús Blöndal í nefnd um hlustaraamatöra 1946: er hann sami maður og Magnús Blöndal TF3MB? Hér skráður án kallmerkis."),
    R(10, "óvíst", "Magnús Magnússon í fræðslunefnd 1946: er hann sami maður og Magnús Magnússon TF7MC? Hér skráður án kallmerkis."),
    R(10, "annað", "Hverjir í fyrstu stjórninni 1946 fengu síðar kallmerki, og hver? Einar Pálsson fékk TF3EA 1947; hinir eru skráðir án kallmerkis."),
])

# ---------- 1947-u10-02 ----------
write("1947-u10-02", [
    ART("Síða radioamatöra", "reglur",
        "Síðan fellur að mestu niður því reglugerðin um sendileyfi beið enn staðfestingar ráðherra og póst- og símamálastjóra. "
        "Börge Otzen, formaður danskra radíóamatöra, biður íslenska amatöra að hlusta á Dani á 20 m; stjórnin hvetur félaga til að kaupa Útvarpstíðindi.",
        35, 35, mentioned=[P("Börge Otzen"), P("Sigurður Halldórsson")],
        tags=["reglugerð", "leyfismál", "Danmörk", "20 m", "Útvarpstíðindi"],
        notes="Útvarpstíðindi eru sögð „eina málgagn félagsins“."),
], officials=[O("Sigurður Halldórsson", "ritstjóri", "ritstjóri síðu félagsins í Útvarpstíðindum", 1947, 35, source="grein")],
   editors=[P("Sigurður Halldórsson")],
   terms=[
    T("reglugerð um sendileyfi", ["reglugerð"], ["licensing regulations"], "annað",
      "Fyrstu reglur um sendileyfi áhugamanna, sem biðu staðfestingar snemma árs 1947.",
      "beðið var eftir staðfestingu á reglugerð um sendileyfi alveg fram til þess að Útvarpstíðindin fóru í pressuna", 35),
    T("R.D.R.", [], [], "stofnun",
      "Skammstöfun á félagi danskra radíóamatöra eins og hún er prentuð hér (danska landsfélagið heitir annars E.D.R.).",
      "Hr. Börge Otzen, form. danskra radioamatöra (R.D.R.), sendi félagi íslenzkra radioamatöra símskeyti", 35, check=True),
    T("málgagn", [], ["organ", "official publication"], "annað",
      "Blað eða rit sem flytur mál félags; hér Útvarpstíðindi sem eina málgagn Í.R.A.",
      "vegna þess að þau eru eina málgagn félagsins", 35),
], review=[
    R(35, "annað", "Formaður danskra radíóamatöra, Börge Otzen, er sagður formaður „R.D.R.“; danska landsfélagið hét E.D.R. (sbr. 17. tbl. 1946). Prentvilla eða annað félag?"),
])

# ---------- 1947-u10-04 ----------
write("1947-u10-04", [
    ART("Væntanleg reglugerð um radíóleyfi áhugamanna", "reglur",
        "Reglugerðin var enn óbirt; síðan segir frá væntanlegum skilyrðum: tíðnisvið á 14, 28, 50, 144, 220 og 440 Mc, mest 50 W á plötu, "
        "umsækjendur 16 ára og í Í.R.A., morse 60 stafir á mínútu og kunnátta í Q-skammstöfunum, tíðnimælir á hverri stöð.",
        81, 81, tags=["reglugerð", "tíðnisvið", "leyfismál", "próf"], inferred=True,
        notes="Undir fyrirsögninni „Félag radíóamatöra“; titillinn saminn fyrir skrána."),
    ART("Q.-málið: spurningar", "námskeið",
        "Listi yfir alþjóðlegu Q-skammstafanirnar í spurnarformi (QRA–QUM) úr II. viðauka reglna um loftskeytaviðskipti; svörin birtust í næsta blaði.",
        81, 83, tags=["Q-kóðar", "skammstafanir", "morse"],
        notes="Listinn sjálfur er aðeins í skönnunum (bls. 81–83), ekki skráður orð fyrir orð."),
], terms=[
    T("öldusvið", ["öldusviðin"], ["frequency band"], "tækniorð",
      "Tíðnisvið sem sendingar eru leyfðar á.",
      "Amatörsíðan hefur frétt, að öldusviðin, sem leyfð verði fyrst um sinn, verði sem hér segir", 81),
    T("kr/s", ["kílóríð/sek."], ["kc/s", "kHz"], "skammstöfun",
      "Kílóríð á sekúndu (kílórið), þ.e. kHz.",
      "14020—14380 kr/s — A1 eingöngu", 81, check=True),
    T("mr/s", ["megaríð/sek.", "Mr/sek", "M rið/sek"], ["Mc/s", "MHz"], "skammstöfun",
      "Megaríð á sekúndu, þ.e. MHz.",
      "28—29.7 mr/s — A1, A3", 81, check=True),
    T("A1", [], ["A1 (CW)"], "skammstöfun",
      "Útsendingarflokkur: ómótuð morsesending (CW).", "14020—14380 kr/s — A1 eingöngu", 81),
    T("A2", [], ["A2 (tone-modulated telegraphy)"], "skammstöfun",
      "Útsendingarflokkur: tónmótuð morsesending.", "50—54 — A1, A2, A3", 81),
    T("A3", [], ["A3 (AM telephony)"], "skammstöfun",
      "Útsendingarflokkur: talsending með styrkmótun (AM).", "28—29.7 mr/s — A1, A3", 81),
    T("Q skammstöfun", ["Q-skammstafanir", "Q-málið"], ["Q code"], "skammstöfun",
      "Alþjóðlegar þriggja stafa skammstafanir sem byrja á Q og eru notaðar í loftskeytaviðskiptum.",
      "Morsekunnátta mun verða miðuð við 60 stafi á mínútu og hæfni í notkun Q skammstafana.", 81),
    T("ölduriðsmælir", [], ["frequency meter"], "tækniorð",
      "Mælir til að mæla tíðni sendis.",
      "Krafist mun verða af öllum sendistöðvum að ölduriðsmælir sé til taks", 81, check=True),
    T("bylgjumælir", [], ["wavemeter"], "tækniorð",
      "Tæki til að mæla bylgjulengd (tíðni) sendis.",
      "mun bylgjumælir, útbúinn sveifluvaka, verða að fylgja stöðinni", 81),
    T("rás", ["síðasta rás"], ["stage"], "tækniorð",
      "Stig í sendi eða magnara; „síðasta rás“ = lokastig.",
      "Mesta orka, sem leyfð verður, mun vera 50w á plötu síðustu rásar.", 81, check=True),
    T("amatörviðskipti", [], ["amateur communications"], "annað",
      "Fjarskipti milli radíóamatöra.",
      "munu þeir, sem hlustað hafa á amatörviðskipti, hafa heyrt þær notaðar", 81),
])

# ---------- 1947-u10-05 ----------
write("1947-u10-05", [
    ART("Viðvörun stjórnar Í.R.A.", "reglur",
        "Reglugerðin er enn ekki komin til framkvæmda. Stjórnin skorar á félagsmenn að senda ekki án leyfis og segist munu kæra hvern sem hún veit að sendir í leyfisleysi.",
        116, 116, tags=["reglugerð", "ólöglegar sendingar", "leyfismál"], inferred=True,
        notes="Undir fyrirsögninni „Félag radíóamatöra“; titillinn saminn fyrir skrána."),
    ART("Bandarískir amatörar", "dx",
        "Bandarískir amatörar hafa fengið nýtt band, 27,185–27,455 Mr/sek, og biðja um hlustun þar; skýrt að kallmerki eins og W1VE/9 merkir hreyfanlega stöð í 9. kallsvæði.",
        116, 116, calls=["W1VE"], tags=["Bandaríkin", "11 m", "kallmerki", "hreyfanleg stöð"],
        notes="Kallmerkið er prentað „WIVE“ (W1VE). Sama klausa var endurprentuð í 8. tbl. 1947."),
    ART("Q-skammstafanir: svör", "námskeið",
        "Svörin við Q-skammstöfununum (QRA–QUM) sem birtust sem spurningar í síðasta blaði; skýrt að spurningarmerki á eftir skammstöfun gerir hana að spurningu.",
        116, 119, tags=["Q-kóðar", "skammstafanir", "morse"],
        notes="Listinn er á bls. 116–117 og 119 (bls. 118 er annað efni); ekki skráður orð fyrir orð."),
], terms=[
    T("W", ["W stöð"], ["W (US prefix)"], "skammstöfun",
      "Forskeyti bandarískra kallmerkja; haft um bandaríska amatöra og stöðvar þeirra.",
      "hafa W (bandarískir amatörar fengið nýtt band", 116),
    T("landshluti", [], ["call area", "call district"], "tækniorð",
      "Kallsvæði innan lands, táknað með tölustaf í kallmerkinu (t.d. W 9).",
      "W1VE er með hreyfanlega stöð og er staddur í W 9 landshluta", 116, check=True),
    T("leyfisleysi", [], ["unlicensed operation"], "annað",
      "Það að senda án sendileyfis.",
      "kæra hvern þann mann, sem hún veit um, sem sendir í leyfisleysi", 116),
], review=[
    R(116, "leiðrétt", "Í „Bandarískir amatörar“ er kallmerkið prentað „WIVW/ 9“ og „WIVE“; skráð sem W1VE (I fyrir 1)."),
])

# ---------- 1947-u10-06 ----------
write("1947-u10-06", [
    ART("Reglugerðin komin: fyrsta kallmerkið TF3EA", "reglur",
        "Reglugerðin er loks komin. Einar Pálsson, formaður Í.R.A., hefur fengið leyfi og kallmerkið TF3EA, og félagið hefur fengið pósthólf 1080 í Reykjavík.",
        139, 139, mentioned=[P("Einar Pálsson", "TF3EA")], tags=["reglugerð", "kallmerki", "leyfismál", "TF3EA"], inferred=True,
        notes="Undir fyrirsögninni „Félag radíóamatöra“; titillinn saminn fyrir skrána."),
    ART("Reglur um radíó-leyfi áhugamanna", "reglur",
        "Fullur texti fyrstu reglna um radíóleyfi áhugamanna (1.–16. gr.): skilyrði (íslenskur ríkisborgari, 16 ára, félagi í Félagi íslenzkra radíóamatöra), "
        "hlustunar-, morse-, tal- og smíðaleyfi, prófkröfur, 50 W, tíðnisvið, dagbók og leyfisgjald 100 kr.",
        139, 141, tags=["reglugerð", "leyfismál", "próf", "tíðnisvið", "leyfisgjald"],
        notes="Settar samkvæmt 4. gr. reglugerðar frá 9. maí 1942; dagsetning reglnanna sjálfra kemur ekki fram."),
], officials=[O("Einar Pálsson", "formaður", "formaður", 1947, 139, source="grein", call="TF3EA")],
   terms=[
    T("radíó-leyfi", ["radíóleyfi"], ["radio licence"], "tækniorð",
      "Leyfi póst- og símamálastjórnar til að reka radíóstöð áhugamanns.",
      "Reglur um radíó-leyfi áhugamanna", 139),
    T("hlustunarleyfi", [], ["listener's licence"], "tækniorð",
      "Leyfi til að hlusta á radíóviðskipti áhugamanna; ekkert próf þurfti.",
      "Hlustunarleyfi, þ. e. leyfi til að hlusta á radíó-viðskipti áhugamanna", 139),
    T("morse-leyfi", ["morseleyfi"], ["CW licence"], "tækniorð",
      "Leyfi til morseviðskipta við aðra áhugamenn (1947).",
      "morse-leyfi, þ. e. leyfi til þess að hafa morse-viðskipti við aðra áhugamenn", 139),
    T("tal-leyfi", ["talleyfi"], ["phone licence"], "tækniorð",
      "Leyfi til talviðskipta við aðra áhugamenn (1947).",
      "tal-leyfi, þ. e. leyfi til þess að hafa talviðskipti við aðra áhugamenn", 139),
    T("smíðaleyfi", ["smíða-leyfi"], ["construction licence"], "tækniorð",
      "Leyfi til að setja saman og setja upp viðtæki, senditæki og loftnet til eigin nota (1947).",
      "smíðaleyfi, þ. e. leyfi til þess að setja saman og setja upp til eigin afnota radíóviðtæki og senditæki", 139),
    T("kallmerki", [], ["callsign"], "tækniorð",
      "Auðkenni stöðvar, á Íslandi byrjar það á TF.",
      "hefur t. d. formaður I. R. A., Einar Pálsson, fengið leyfi og kallmerkið T F 3 E A", 139),
    T("Félag íslenzkra radíóamatöra", [], ["ÍRA"], "stofnun",
      "Heiti félagsins í reglunum 1947; aðild var skilyrði fyrir leyfi.",
      "vera félagi í Félagi íslenzkra radíóamatöra", 139),
    T("útvarpsnotandi", [], ["licensed radio listener"], "annað",
      "Sá sem greiðir afnotagjald af útvarpi; skilyrði fyrir leyfi 1947.",
      "vera skráður útvarpsnotandi", 139, check=True),
    T("útvarpsvirki", ["útvarpsvirkjar"], ["radio technician"], "tækniorð",
      "Iðnaðarmaður sem smíðar og gerir við útvarpstæki.",
      "Loftskeytamenn og útvarpsvirkjar þurfa ekki að taka próf í því", 139),
    T("símafræðingur", [], ["telegraph engineer"], "annað",
      "Menntaður starfsmaður símans (símatæknifræðingur).",
      "Rafmagnsverkfræðingum og símafræðingum er hægt að veita tal- og smíðaleyfi án prófs", 139, check=True),
    T("raforkuvirki", [], ["electrical installation"], "tækniorð",
      "Rafbúnaður og lagnir; um þær giltu sérstakar reglur.",
      "enn fremur í gildandi reglum um raforkuvirki", 139),
    T("öldutíðni", ["öldutíðnir"], ["frequency"], "tækniorð",
      "Tíðni radíóbylgju.",
      "Sendirinn skal vera eins stöðugur á öldutíðninni og eins laus við aukasveiflur og alþjóðareglur mæla fyrir um.", 140),
    T("aukasveifla", ["aukasveiflur"], ["spurious emission"], "tækniorð",
      "Óæskileg sveifla eða útgeislun utan þeirrar tíðni sem sent er á.",
      "eins laus við aukasveiflur og alþjóðareglur mæla fyrir um", 140),
    T("rakstraumur", [], ["direct current"], "tækniorð",
      "Jafnstraumur (DC), andstætt riðstraumi.",
      "má eingöngu nota plötuorku úr rakstraum með sem allra minnstum gárum", 140),
    T("gári", ["gárar"], ["ripple"], "tækniorð",
      "Riðstraumsleifar í afriðuðum straumi.",
      "plötuorku úr rakstraum með sem allra minnstum gárum", 140, check=True),
    T("tónmótun", [], ["tone modulation"], "tækniorð",
      "Mótun morsesendingar með hljóðtóni (útsendingarflokkur A2).",
      "notkun A2 (tónmótun) er bönnuð", 140),
    T("mögnunarstig", [], ["amplifier stage"], "tækniorð",
      "Stig í magnara eða sendi; síðasta mögnunarstig = lokastig.",
      "Rakstraumsorkan á plötuna í síðasta mögnunarstigi má ekki vera meiri en 50 wött.", 140),
    T("öldutíðnimælir", [], ["frequency meter"], "tækniorð",
      "Nákvæmur mælir á tíðni sendis.",
      "Á stöðinni verður að vera til nákvæmur öldutíðnimælir", 140),
    T("megaríð/sek.", ["megaríð", "kílóríð/sek."], ["megacycles per second", "MHz"], "tækniorð",
      "Eining tíðni, milljón rið á sekúndu (MHz); kílóríð = kHz.",
      "28—29,7 megaríð/sek. — A1 eða A3.", 140),
    T("dagbók", [], ["logbook"], "tækniorð",
      "Skrá yfir sendingar og sambönd stöðvar, skylda samkvæmt reglunum.",
      "Við stöðina skal halda dagbók, þar sem skrifað er, hvenær sending byrjar og hvenær hún hættir", 140),
    T("leyfisgjald", [], ["licence fee"], "annað",
      "Árgjald fyrir radíóleyfi; 100 kr. fyrir fyrsta leyfið 1947.",
      "skal greiða kr. 100.00 í leyfisgjald fyrir fyrsta leyfið", 141),
    T("símamálastjórnin", ["póst- og símamálastjórnin"], ["Telecommunications Administration"], "stofnun",
      "Stjórn síma- og fjarskiptamála sem veitti leyfin og hafði eftirlit með stöðvunum.",
      "Þegar símamálastjórnin telur það nauðsynlegt, getur hún lokað stöðinni alveg", 141),
    T("rafmagnseftirlit ríkisins", [], ["State Electrical Inspectorate"], "stofnun",
      "Ríkisstofnun sem skoðaði raforkuvirki og tæki.",
      "skulu þau skoðuð af eftirlitsmönnum frá póst- og símamálastjórninni og frá rafmagnseftirliti ríkisins", 140),
], review=[
    R(139, "ósamræmi", "Í CQ TF 1999 (1999-c17-03) segir að fyrsta reglugerðin hafi komið 1946, en hér birtast reglurnar 7. apríl 1947 og 3. febrúar 1947 biðu þær enn staðfestingar ráðherra (10. árg., 2. tbl.). Hvenær voru þær staðfestar eða birtar í Lögbirtingablaðinu?"),
])

# ---------- 1947-u10-08 ----------
write("1947-u10-08", [
    ART("Innlendar fréttir: frá starfsemi Í.R.A.", "félagsstarf",
        "Frá fundi Í.R.A. 13. apríl 1947: félagsmenn rúmlega 200, leitað að húsnæði, námskeið fyrir próf (Ingólfur Matthíasson), "
        "ráðlagðar bækur og QST, félagið útvegar efni (pósthólf 1080). Aðeins einn íslenskur amatör er tekinn til starfa: TF3EA (Einar Pálsson) á 14 Mc.",
        176, 177, mentioned=[P("Ingólfur Matthíasson"), P("Einar Pálsson", "TF3EA")],
        tags=["félagsfundur", "námskeið", "félagsaðstaða", "bækur", "TF3EA"]),
    ART("Erlendar fréttir", "dx",
        "Tékkneskir amatörar starfa aftur með forskeytin OK1–OK3 og þrjá leyfisflokka (100, 50 og 15 W); endurtekin klausan um nýtt band bandarískra amatöra og merkinguna W1VE/9.",
        177, 177, calls=["W1VE"], tags=["Tékkóslóvakía", "Bandaríkin", "leyfisflokkar", "kallmerki"],
        notes="Klausan um bandaríska amatöra er nær orðrétt sú sama og í 5. tbl. 1947; kallmerkið prentað „WIVE“."),
], terms=[
    T("hlustunaramatör", [], ["short-wave listener", "SWL"], "tækniorð",
      "Áhugamaður sem hlustar á amatörsendingar án þess að senda.",
      "æskilegt væri að hlustunaramatörum fjölgaði", 176),
    T("sendilampi", ["sendilampar"], ["transmitting valve"], "tækniorð",
      "Rafeindalampi gerður fyrir sendi.",
      "eru það helzt sendilampar, spennar og krystallar, sem panta þarf", 177),
    T("spennir", ["spennar"], ["transformer"], "tækniorð",
      "Rafbúnaður sem breytir spennu riðstraums.",
      "eru það helzt sendilampar, spennar og krystallar, sem panta þarf", 177),
    T("krystall", ["krystallar"], ["crystal"], "tækniorð",
      "Kvartskristall sem stýrir tíðni sendis.",
      "eru það helzt sendilampar, spennar og krystallar, sem panta þarf", 177),
    T("stuttbylgjutæki", [], ["short-wave set"], "tækniorð",
      "Viðtæki (eða sendir) fyrir stuttbylgjur.",
      "lýsingar á einföldum og ódýrum stuttbylgjutækjum birtust hér í blaðinu", 176),
    T("M rið/sek.", ["M rið/sek"], ["Mc/s", "MHz"], "skammstöfun",
      "Megarið á sekúndu = MHz.",
      "má oft heyra til hans að kvöldinu á 14 M rið/sek. bandinu", 177),
    T("leyfisflokkur", ["flokkur"], ["licence class"], "tækniorð",
      "Flokkur amatörleyfis með tilteknum réttindum (afli, tíðnum).",
      "Leyfi þeirra skiptast í þrjá flokka með mismunandi réttindum", 177),
], review=[
    R(176, "annað", "Hverjir kenndu á námskeiðinu vorið 1947 (sbr. 9. tbl. 1947, þar sem einn kennarinn var fjarverandi)? Aðeins Ingólfur Matthíasson er nefndur."),
])

# ---------- 1947-u10-09 ----------
write("1947-u10-09", [
    ART("Fyrsti radíóamatörinn tekinn til starfa: viðtal við Einar Pálsson", "viðtal",
        "Einar Pálsson, fyrsti íslenski amatörinn með sendileyfi, hefur starfað í hálfan mánuð og náð 180 stöðvum í um 30 löndum, "
        "m.a. Baffinslandi, Finnlandi, San Juan og Kúbu. Stöðin er ECO, isolation og driver/doubler, 30 W, viðtækið HRO; sagt frá VFO og nýrri viðskiptatækni á 20 m.",
        200, 201, mentioned=[P("Einar Pálsson", "TF3EA")], tags=["TF3EA", "viðtal", "DX", "20 m", "VFO", "stöð"],
        notes="Fyrirsögnin er prentuð „Fyrstu radióamatörinn tekinn til starfa“."),
    ART("Námskeiðið", "námskeið",
        "Námskeiði í radíótækni sem átti að hefjast 7. maí 1947 var frestað til föstudagsins 9. maí vegna fjarveru eins kennarans.",
        201, 201, tags=["námskeið", "ÍRA"]),
    ART("Smíði tækis", "tækni",
        "Smíðalýsingu á viðtæki sem átti að birtast er frestað, þar sem svo fáir félagar hafa enn fengið smíðaleyfi.",
        201, 201, tags=["smíði", "viðtæki", "smíðaleyfi"]),
], terms=[
    T("ECO", [], ["electron-coupled oscillator"], "skammstöfun",
      "Rafeindatengdur sveifluvaki, fyrsta stig í sendi.",
      "Stöðin, sem Einar er með núna, er ECO + isolation + driver/doubler", 200),
    T("isolation", [], ["buffer stage"], "tökuorð",
      "Einangrunarstig (buffer) milli sveifluvaka og magnara.",
      "ECO + isolation + driver/doubler; 30 W input", 200, check=True),
    T("driver/doubler", [], ["driver/doubler stage"], "tökuorð",
      "Drifstig sem jafnframt tvöfaldar tíðnina.",
      "ECO + isolation + driver/doubler; 30 W input", 200),
    T("input", [], ["input power"], "tökuorð",
      "Inngangsafl lokastigs sendis.",
      "driver/doubler; 30 W input, loftnets tuner og vanalegt móttökuloftnet", 200),
    T("loftnets tuner", [], ["antenna tuner"], "tökuorð",
      "Búnaður sem aðlagar loftnet að sendi (loftnetsaðlögun).",
      "30 W input, loftnets tuner og vanalegt móttökuloftnet", 200),
    T("logg-bók", [], ["logbook"], "tökuorð",
      "Dagbók stöðvar þar sem öll sambönd eru skráð.",
      "eins og lög mæla fyrir, eru öll viðskipti skráð í logg-bók", 200),
    T("CQ", [], ["CQ (general call)"], "skammstöfun",
      "Almennt kall til allra stöðva.",
      "Áður kallaði maður út CQ og hlustaði svo um allt sviðið eftir svari.", 201),
    T("VFO", [], ["variable-frequency oscillator"], "skammstöfun",
      "Stillanlegur sveifluvaki, sem leyfir að svara á sömu tíðni og kallað var.",
      "90% af öllum amatörstöðvum hafa VFO nú orðið", 201),
    T("öldulengd", [], ["wavelength", "frequency"], "tækniorð",
      "Bylgjulengd; hér í merkingunni tíðni sem sent er á.",
      "Nú hlustar maður á sömu öldulengd og maður kallaði.", 201),
    T("frequensband", [], ["frequency band"], "tökuorð",
      "Tíðnisvið sem eitt samband tekur.",
      "hvert samband tekur aðeins eitt frequensband í stað tveggja", 201),
    T("land", ["nýtt land"], ["country (DXCC entity)"], "annað",
      "Í DX: land eða landsvæði sem telst sérstakt í samböndum; „nýtt land“ = land sem maður hefur ekki áður haft samband við.",
      "hann væri að ná í nýtt land", 200),
    T("viðskiptatækni", [], ["operating technique"], "annað",
      "Aðferð við að ná og halda samböndum.",
      "hafi ný viðskiptatækni verið tekin upp á 20 metrum", 201),
], review=[
    R(200, "leiðrétt", "Fyrirsögnin er prentuð „Fyrstu radióamatörinn tekinn til starfa“; skráð sem „Fyrsti radíóamatörinn tekinn til starfa“."),
])

print(f"wrote {len(ISSUES)} issues to {OUT}")
