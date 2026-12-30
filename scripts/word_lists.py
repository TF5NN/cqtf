#!/usr/bin/env python3
"""Two lists from the check pass (data/term_check.json):

  word-review/index.html        the words that are still unknown (`óvíst`), as a page the club can answer: same look and
                                answer box as the questions page (template from review_page.py), numbers O-001 … that stay
                                fixed (data/term_questions.json)
  ORD-SEM-EIGA-EKKI-VID.md      the words judged not to belong (`á ekki við`), for TF5NN to look over
"""
import datetime, json, re, sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "scripts"))
import review_page, termcheck

NUMBERS = R / "data/term_questions.json"
KINDS = {"tækniorð": "tækni", "skammstöfun": "skamm", "stofnun": "stofn"}


def clean(s):
    """Notes were written for the check pass; drop its own jargon."""
    s = re.sub(r"\s*\[Var [^\]]*\]", "", s)
    for a, b in (("Flaggaða dæmið", "Dæmið"), ("Óflögguðu merkingarnar", "Aðrar merkingar"), ("í idord (FLUG)", "í flugorðasafni"),
                 ("engin færsla í idord", "ekkert fannst í íðorðasöfnum"), ("RAFT hefur", "Raftækniorðasafn hefur")):
        s = s.replace(a, b)
    return s.strip()


def first_flagged(i):
    return next(e for e in termcheck.words()[i] if e["check"])


def club_page(done):
    issues = review_page.ISSUES
    num = json.load(open(NUMBERS)) if NUMBERS.exists() else {}
    ids = [i for i, r in done.items() if r["verdict"] == "óvíst"]
    for i in sorted(set(ids) - set(num)):
        num[i] = max(num.values(), default=0) + 1
    NUMBERS.write_text(json.dumps(num, ensure_ascii=False, indent=1) + "\n")
    rows = []
    for i in ids:
        e, r = first_flagged(i), done[i]
        iss = issues[e["issue"]]
        guess = r["meaning"].strip()
        rows.append({"id": f"O-{num[i]:03d}", "n": num[i], "term": e["term"], "sec": KINDS.get(e["kind"], "slang"), "kind": e["kind"],
                     "issue": e["issue"], "label": iss["label"], "year": iss["year"], "page": e["page"],
                     "url": review_page.page_url(iss, e["page"]),
                     "text": f"„{' '.join(e['quote'].split())}“", "guess": guess, "note": clean(r["note"])})
    rows.sort(key=lambda x: x["n"])
    t = review_page.TEMPLATE
    def rep(a, b):
        nonlocal t
        assert t.count(a) == 1, (t.count(a), a)
        t = t.replace(a, b)
    rep("<title>Vafaatriði í efnisyfirliti CQ TF</title>", "<title>Óviss orð úr CQ TF</title>")
    t = re.sub(r'(<meta name="claude:search" content=")[^"]*', r"\1Words from the Icelandic amateur radio newsletter CQ TF whose meaning is still unknown: slang, abbreviations, technical words and organisations, each with a quote, a guess and a link to the page. Readers type what the word means, the answers stay in their browser, and one button copies them all to send back. Green-and-paper look; in Icelandic.", t, count=1)
    rep("CQ TF · EFNISYFIRLIT", "CQ TF · ORÐASAFN")
    rep("<h1>Vafaatriði sem þarf að svara</h1>", "<h1>Hvað merkja þessi orð?</h1>")
    a = t.index('<p class="lede">'); b = t.index("</p>", a)
    t = t[:a] + ('<p class="lede">Verið er að safna orðum íslenskra radíóamatöra úr CQ TF frá 1964 til dagsins í dag. Þessi orð er ekki hægt að skýra '
                 'út frá blöðunum sjálfum. Kannski manst þú hvað þau merkja, hver notaði þau eða fyrir hvað skammstöfunin stendur. '
                 'Tilgáturnar eru gerðar með gervigreind og eru óstaðfestar.') + t[b:]
    rep("í reitinn undir spurningu, eða smelltu á „Rétt“ eða „Veit ekki“.", "í reitinn undir orðinu, eða smelltu á „Tilgátan er rétt“ eða „Veit ekki“.")
    rep('placeholder="Leita, t.d. TF3KB, gjaldkeri, 1980"', 'placeholder="Leita, t.d. loftnet, 1986"')
    rep('<label class="only"><input type="checkbox" id="showdone">', '<label class="only" hidden><input type="checkbox" id="showdone">')
    rep("label.only input{", "label.only[hidden]{display:none}\n.term{font-size:21px;font-weight:650;margin:4px 0 0}.guess{margin:0 0 6px;max-width:75ch}.why{margin:0 0 10px;max-width:75ch;color:var(--muted);font-size:15px}\nlabel.only input{")
    rep('"cqtf-vafaatridi-v1"', '"cqtf-ovissord-v1"')
    a = t.index("const SECS = ["); b = t.index("];", a)
    t = t[:a] + '''const SECS = [
  ["slang", "Slangur, tökuorð og fleira", "Gælunöfn, orðatiltæki og orð úr daglegu máli félagsmanna."],
  ["skamm", "Skammstafanir", "Fyrir hvað stendur skammstöfunin?"],
  ["stofn", "Félög og stofnanir", "Hvaða félag eða stofnun er þetta?"],
  ["tækni", "Tækniorð", "Þar á meðal nýyrði af orðinu „vak“ frá 1986."]
''' + t[b:]
    rep("[it.id, it.text, it.label", "[it.id, it.term, it.guess, it.note, it.text, it.label")
    rep('''<p class="q">${it.done ? "<b>Spurning:</b> " : ""}${esc(it.text)}</p>''',
        '''<p class="term">${esc(it.term)}</p><p class="q">${esc(it.text)}</p>${it.guess ? `<p class="guess"><b>Tilgáta:</b> ${esc(it.guess)}</p>` : ""}<p class="why">${esc(it.note)}</p>''')
    rep('''data-v="Rétt eins og skráð er.">Rétt</button>''', '''data-v="Tilgátan er rétt."${it.guess ? "" : " hidden"}>Tilgátan er rétt</button>''')
    rep('if (k === "upplys" && it.issue !== cur)', 'if (false)')
    rep('''const where = it.sec === "upplys" ? "" : (it.label''', '''const where = (it.label''')
    t = t.replace("opin atriði", "orð").replace("opnum svarað", "orðum svarað")
    rep('''    `<div class="fig"><b>${DONE.length}</b><span>afgreidd</span></div>` +\n''', "")
    rep("Svör við vafaatriðum í efnisyfirliti CQ TF (listi", "Svör um óviss orð úr CQ TF (listi")
    rep('`${it.id}${it.issue ?', '`${it.id} ${it.term}${it.issue ?')
    rep("undir einhverri spurningu.", "undir einhverju orði.")
    a = t.index("Atriðanúmerin (V-001"); b = t.index("svör berast.", a) + len("svör berast.")
    t = t[:a] + "Númerin (O-001 …) breytast aldrei, svo það má líka vísa í þau í venjulegum pósti." + t[b:]
    data = json.dumps(rows, ensure_ascii=False).replace("<", "\\u003c")
    t = t.replace("__DATA__", data).replace("__DATE__", datetime.date.today().strftime("%-d.%-m.%Y")).replace("__INDEX__", review_page.INDEX_URL)
    out = R / "word-review/index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(t)
    print(f"{out.relative_to(R)}: {len(rows)} words")


def own_list(done):
    groups = {"Prentvillur og mislestur": [], "Nöfn á fyrirtækjum, vörum, ritum og félögum utan áhugamálsins": [], "Almenn orð í venjulegri merkingu": []}
    names = list(groups)
    for i, r in done.items():
        if r["verdict"] != "á ekki við":
            continue
        e, note = first_flagged(i), clean(r["note"])
        g = (0 if re.search(r"villa|[Mm]isrit|[Mm]islestur|vantar aðeins orðabil", note) else
             1 if re.search(r"[Hh]eiti á|[Vv]öruheiti|[Nn]afn |fyrirtæki|Félag |auglýs", note) else 2)
        iss = review_page.ISSUES[e["issue"]]
        esc = lambda s: " ".join(s.split()).replace("|", "/")
        groups[names[g]].append((e["term"].lower(), f"| **{esc(e['term'])}** | „{esc(e['quote'])}“ ([{e['issue']} bls. {e['page']}]({review_page.page_url(iss, e['page'])})) | {esc(note)} |"))
    n = sum(map(len, groups.values()))
    out = [f"# Orð sem eiga ekki við ({n})", "",
           "Orð úr CQ TF sem gervigreind mat að ættu ekki heima í orðasafni radíóamatöra. Þau eru aðeins merkt, engu hefur verið eytt.",
           "Ef orð á heima í safninu, láttu vita hvaða orð það er og hvað það merkir.", ""]
    for g, rows in groups.items():
        out += [f"## {g} ({len(rows)})", "", "| Orð | Dæmi | Ástæða |", "|---|---|---|", *(x for _, x in sorted(rows)), ""]
    f = R / "ORD-SEM-EIGA-EKKI-VID.md"
    f.write_text("\n".join(out))
    print(f"{f.name}: {n} words", {k: len(v) for k, v in groups.items()})


if __name__ == "__main__":
    done = termcheck.store()
    club_page(done)
    own_list(done)
