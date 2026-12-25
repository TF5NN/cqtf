#!/usr/bin/env python3
"""Collect everything that needs a human look into VAFAATRIDI.md, each point with a permanent ID (V-001, ...).

Sources, re-read on every run:
  1. the `review` list in each data/articles/*.json (written by the indexing agent),
  2. articles with confidence "low",
  3. cross-issue checks: the same full name with more than one callsign, and two holders of a
     single-holder office (formaður, varaformaður, ritari, gjaldkeri) in the same year.

data/review.json is the registry: it maps each point's key to its ID, so IDs never change or get
reused. A point that no longer appears in the sources is kept, marked "horfið" (gone).
Answers go in the registry by hand: set "status" to "leyst" (resolved) or "hafnað" (dismissed)
and write the answer in "svar". Then run this script again (nightly.py runs it after every build).
"""
import collections, datetime, hashlib, json, re, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "data/review.json"
OUT = ROOT / "VAFAATRIDI.md"
ISSUES = {i["id"]: i for i in json.load(open(ROOT / "data/issues.json"))}

def page_url(iss, page):
    """Link to a page: the PDF on ira.is (#page=n), or for Útvarpstíðindi the page on Tímarit.is (printed page numbers)."""
    if iss.get("timarit_first"):
        return f"https://timarit.is/page/{iss['timarit_first'][1] + page - iss['timarit_first'][0]}" if page else iss["url"]
    return iss["url"] + (f"#page={page}" if page else "")

SINGLE = ("formaður", "varaformaður", "ritari", "gjaldkeri")
KIND_LABEL = {"ólæsilegt": "ólæsilegt", "ósamræmi": "ósamræmi", "óvíst": "óvíst",
              "leiðrétt": "leiðrétt", "annað": "annað"}
NEEDS_INFO = ("ólæsilegt", "ósamræmi", "óvíst", "annað")


def fold(s):
    s = unicodedata.normalize("NFKD", s.lower().replace("ð", "d").replace("þ", "th").replace("æ", "ae"))
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def h(*parts):
    return hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()[:10]


def base(call):
    """TF3USN / TF3UST -> TF3US: a trailing N or T probably marks the licence class."""
    return call[:-1] if len(call) >= 6 and call[-1] in "NT" else call


def collect():
    """Return {key: point} for everything the sources currently say."""
    pts = {}
    names = collections.defaultdict(lambda: collections.defaultdict(set))   # folded name -> call -> issues
    shown = {}                                                              # folded name -> printed name
    for f in sorted((ROOT / "data/articles").glob("*.json")):
        d = json.load(open(f))
        iid = d["issue"]
        for r in d.get("review") or []:
            k = f"{f.stem}:{h(r.get('page'), r['kind'], r['text'])}"
            pts[k] = {"issue": iid, "page": r.get("page"), "kind": r["kind"], "text": r["text"], "src": "skráning"}
        for a in d.get("articles", []):
            if a.get("confidence") == "low":
                k = f"{f.stem}:lágt:{h(a['title'])}"
                pts[k] = {"issue": iid, "page": a["pdf_page_start"], "kind": "óvíst", "src": "lítil vissa",
                          "text": f"„{a['title']}“ er skráð með litla vissu. {a.get('notes') or ''}".strip()}
            for p in a["authors"] + a["mentioned"]:
                if p.get("name") and p.get("callsign") and len(p["name"].split()) > 1:
                    names[fold(p["name"])][p["callsign"]].add(iid)
                    shown.setdefault(fold(p["name"]), p["name"])
        for o in d.get("officials") or []:
            if o.get("name") and o.get("callsign") and len(o["name"].split()) > 1:
                names[fold(o["name"])][o["callsign"]].add(iid)
                shown.setdefault(fold(o["name"]), o["name"])
    for n, calls in names.items():
        if len(calls) > 1:
            parts = [f"{c} ({', '.join(sorted(iss))})" for c, iss in sorted(calls.items())]
            if len({base(c) for c in calls}) == 1:
                pts[f"qa:nafn:{n}"] = {
                    "issue": None, "page": None, "kind": "annað", "src": "leyfisflokkur",
                    "text": f"{shown[n]}: {'; '.join(parts)}. Munurinn er aðeins N eða T aftast, sem táknar líklega "
                            "leyfisflokk (t.d. nýliðaleyfi), svo þetta er líklega sami maður sem fékk nýtt leyfi. "
                            "Í skránni eru kallmerkin nú aðskilin."}
            else:
                pts[f"qa:nafn:{n}"] = {
                    "issue": None, "page": None, "kind": "ósamræmi", "src": "samanburður",
                    "text": f"{shown[n]} kemur fyrir með fleiri en einu kallmerki: {'; '.join(parts)}. "
                            "Prentvilla, eða skipti viðkomandi um kallmerki?"}
    offp = ROOT / "data/officials.json"
    if offp.exists():
        by_year = json.load(open(offp))["by_year"]
        for y, rows in sorted(by_year.items()):
            for role in SINGLE:
                hold = {}
                for r in rows:
                    if r["role"] == role:
                        hold.setdefault(r["key"], f"{r['name'] or ''}{', ' if r['name'] and r['callsign'] else ''}{r['callsign'] or ''}")
                if len(hold) > 1:
                    pts[f"qa:embætti:{y}:{role}"] = {
                        "issue": None, "page": None, "kind": "ósamræmi", "src": "samanburður",
                        "text": f"Fleiri en einn {role} skráður árið {y}: {' / '.join(hold.values())}. "
                                "Skipt um á árinu, sami maður undir tveimur kallmerkjum, eða villa?"}
    return pts


def main():
    today = datetime.date.today().isoformat()
    reg = json.load(open(REG)) if REG.exists() else {"next": 1, "items": {}}
    items = reg["items"]
    pts = collect()

    def order(kv):
        k, p = kv
        return (p["issue"] is None, p["issue"] or "", p["page"] or 0, k)

    new = 0
    for k, p in sorted(pts.items(), key=order):
        it = items.get(k)
        if it is None:
            it = items[k] = {"id": f"V-{reg['next']:03d}", "status": "opið", "svar": "", "fyrst": today}
            reg["next"] += 1
            new += 1
        it.update(p, horfið=False, síðast=today)
    for k, it in items.items():
        if k not in pts:
            it["horfið"] = True
    reg["_hjálp"] = ("Skrá yfir vafaatriði. Til að afgreiða atriði: setjið status á \"leyst\" eða \"hafnað\" og "
                     "skrifið svarið í \"svar\". Keyrið svo scripts/review.py. Ekki breyta id.")
    REG.write_text(json.dumps(reg, ensure_ascii=False, indent=1))
    render(items)
    n_open = sum(1 for i in items.values() if i["status"] == "opið" and not i["horfið"])
    print(f"vafaatriði: {n_open} opin, {new} ný, {len(items)} alls")


def where(it, short=False):
    if not it["issue"]:
        return ""
    iss = ISSUES[it["issue"]]
    url = page_url(iss, it["page"])
    if short:
        return f"[bls. {it['page']}]({url})" if it["page"] else f"[blaðið]({url})"
    pg = f", bls. {it['page']}" if it["page"] else ""
    return f"[{iss['label']}{pg}]({url})"


def line(it, short=False):
    w = where(it, short)
    s = f"- **{it['id']}** · *{KIND_LABEL.get(it['kind'], it['kind'])}*{' · ' + w if w else ''}  \n  {it['text']}"
    if it["svar"]:
        src = f" ({it['svar_frá']})" if it.get("svar_frá") else ""
        s += f"  \n  **Svar{src}:** {it['svar']}"
    return s


def render(items):
    its = sorted(items.values(), key=lambda i: int(i["id"][2:]))
    live = [i for i in its if not i["horfið"] and i["status"] == "opið"]
    info = [i for i in live if i["kind"] in NEEDS_INFO and i["src"] not in ("samanburður", "leyfisflokkur")]
    cross = [i for i in live if i["src"] == "samanburður"]
    lic = [i for i in live if i["src"] == "leyfisflokkur"]
    fixed = [i for i in live if i["kind"] == "leiðrétt"]
    done = [i for i in its if i["horfið"] or i["status"] != "opið"]
    L = ["# Vafaatriði í efnisyfirliti CQ TF", "",
         "Hér er haldið utan um það sem kom upp við skráningu blaðanna og þarf að skoða: ólæsilegar síður, "
         "ósamræmi í blöðunum, ágiskanir um höfunda eða kallmerki, og leiðréttingar sem voru gerðar. "
         "Hvert atriði hefur fast auðkenni (t.d. **V-012**) sem breytist aldrei. Vísið í það þegar svarað er, "
         "t.d. „V-012: rétt kallmerki er TF3ATT“.", "",
         f"Uppfært {datetime.date.today().isoformat()}. "
         f"**{len(info)}** atriði þarfnast upplýsinga, **{len(cross)}** koma úr samanburði milli blaða, "
         f"**{len(lic)}** eru líklega nýr leyfisflokkur, "
         f"**{len(fixed)}** leiðréttingar bíða staðfestingar og **{len(done)}** eru afgreidd.", "",
         "Hlekkirnir opna PDF-skjalið á vef ÍRA á réttri síðu.", ""]
    L += ["## Þarf upplýsingar", "",
          "Ólæsilegt efni, ósamræmi í blaðinu og ágiskanir. Hér getur fólk sem man tímana hjálpað.", ""]
    cur = None
    for i in sorted(info, key=lambda i: (i["issue"], i["page"] or 0, int(i["id"][2:]))):
        if i["issue"] != cur:
            cur = i["issue"]
            L += ["", f"### {ISSUES[cur]['label']}", ""]
        L.append(line(i, short=True))
    L += ["", "## Samanburður milli blaða", "",
          "Fundið sjálfkrafa með því að bera blöðin saman. Sumt eru eðlilegar breytingar (stjórnarskipti "
          "á miðju ári, nýtt kallmerki), annað villur.", ""]
    L += [line(i) for i in cross]
    L += ["", "## Líklega nýr leyfisflokkur", "",
          "Sama nafn með kallmerkjum sem eru eins nema N eða T aftast. Líklega ekki villa, en gott að fá staðfest "
          "svo hægt sé að sameina kallmerkin í skránni.", ""]
    L += [line(i) for i in lic]
    L += ["", "## Leiðréttingar til staðfestingar", "",
          "Augljósar prentvillur eða lestrarvillur sem voru leiðréttar við skráningu. Gott að einhver líti yfir.", ""]
    L += [line(i) for i in sorted(fixed, key=lambda i: (i["issue"] or "", i["page"] or 0))]
    if done:
        L += ["", "## Afgreitt", ""]
        for i in done:
            st = "horfið úr gögnunum" if i["horfið"] and i["status"] == "opið" else i["status"]
            L.append(line(i) + f"  \n  *({st})*")
    OUT.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
