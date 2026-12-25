#!/usr/bin/env python3
"""Write review-page/index.html: the open points from data/review.json as a page the club can answer.

Answers are typed into the page, kept in the reader's own browser, and copied out with one button
("Afrita svör") to send to TF5NN. Run scripts/review.py first so the registry is current.
"""
import datetime, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ISSUES = {i["id"]: i for i in json.load(open(ROOT / "data/issues.json"))}

def page_url(iss, page):
    """Link to a page: the PDF on ira.is (#page=n), or for Útvarpstíðindi the page on Tímarit.is (printed page numbers)."""
    if iss.get("timarit_first"):
        return f"https://timarit.is/page/{iss['timarit_first'][1] + page - iss['timarit_first'][0]}" if page else iss["url"]
    return iss["url"] + (f"#page={page}" if page else "")

INDEX_URL = "https://claude.ai/artifact/WruF6L7WrEFVNsko3i2Mv7"


def section(it):
    if it["src"] == "samanburður":
        return "milli"
    if it["src"] == "leyfisflokkur":
        return "leyfi"
    if it["kind"] == "leiðrétt":
        return "leidr"
    return "upplys"


def main():
    reg = json.load(open(ROOT / "data/review.json"))
    rows = []
    for it in reg["items"].values():
        done = it["status"] != "opið"
        if it["horfið"] and not done:
            continue
        iss = ISSUES.get(it["issue"]) if it["issue"] else None
        rows.append({
            "id": it["id"], "n": int(it["id"][2:]), "kind": it["kind"], "sec": section(it),
            "issue": it["issue"] or "", "label": iss["label"] if iss else "", "year": iss["year"] if iss else 0,
            "page": it["page"], "text": it["text"],
            "url": page_url(iss, it["page"]) if iss else "",
            **({"done": 1, "svar": it["svar"], "src": it.get("svar_frá", "")} if done else {}),
        })
    rows.sort(key=lambda r: (r["issue"] == "", r["issue"], r["page"] or 0, r["n"]))
    data = json.dumps(rows, ensure_ascii=False).replace("<", "\\u003c")
    html = TEMPLATE.replace("__DATA__", data).replace("__DATE__", datetime.date.today().strftime("%-d.%-m.%Y")) \
                   .replace("__INDEX__", INDEX_URL)
    out = ROOT / "review-page/index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html)
    print(f"{out.relative_to(ROOT)}: {sum(1 for r in rows if not r.get('done'))} open points, "
          f"{sum(1 for r in rows if r.get('done'))} resolved")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="is">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Vafaatriði í efnisyfirliti CQ TF</title>
<meta name="claude:search" content="Open questions from indexing the Icelandic amateur radio newsletter CQ TF: unreadable pages, conflicting callsigns, guessed authors and corrections, each with a permanent ID and a link to the PDF page. Readers type an answer under each question, the answers stay in their browser, and one button copies them all to send back. Green-and-paper look like the index itself; in Icelandic.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400..700&family=IBM+Plex+Mono:wght@400;500;600&display=swap">
<style>
:root{color-scheme:light dark;
--bg:light-dark(#f7f8f3,#0f1917);--surface:light-dark(#fcfdf8,#15221f);--soft:light-dark(#edf2e9,#1c3229);
--line:light-dark(#dfe5de,#263732);--line2:light-dark(#cdd9ce,#30433c);--ink:light-dark(#142f32,#f3f7f1);
--text:light-dark(#3c5050,#c4d4c0);--muted:light-dark(#5c6d66,#9bb1a2);--green:light-dark(#1f6a53,#8fd3b4);
--band:light-dark(#203b3d,#11302a);--mint:#bce3bc;--amber:light-dark(#f7f1df,#2b2718);--amber-ink:light-dark(#765920,#e3ba70);
--blue:light-dark(#e9edf2,#1f2b38);--blue-ink:light-dark(#4f6781,#a0b7d2);
--mono:'IBM Plex Mono',ui-monospace,Menlo,Consolas,monospace;--sans:'DM Sans','Segoe UI',system-ui,Arial,sans-serif}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 var(--sans);overflow-x:clip}
a{color:var(--green);text-underline-offset:3px}
.wrap{max-width:1040px;margin:0 auto;padding:0 20px}
header.band{background:var(--band);color:#f3f7f1;padding:34px 0 30px}
.brand{display:flex;align-items:center;gap:12px;font:600 13px var(--mono);letter-spacing:.04em;color:var(--mint)}
.brand svg{width:34px;height:34px;stroke:var(--mint);stroke-width:1.8;fill:none;stroke-linecap:round}
h1{font-size:clamp(30px,5vw,46px);line-height:1.08;margin:18px 0 12px;letter-spacing:-.01em;color:#fff}
.lede{max-width:66ch;color:#d6e4d6;margin:0}
.lede a{color:var(--mint)}
.figs{display:flex;flex-wrap:wrap;gap:28px;margin-top:24px}
.fig b{display:block;font:600 34px/1 var(--mono);color:#fff}
.fig span{font-size:14px;color:#b9cdbb}
.how{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:26px 0 8px;padding:0;list-style:none;counter-reset:s}
.how li{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:14px 16px;color:var(--text);font-size:15px}
.how li strong{display:block;color:var(--ink);margin-bottom:2px}
.tools{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:12px 0}
.tools .wrap{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.chip{font:500 14px var(--sans);min-height:40px;padding:0 14px;border-radius:20px;border:1px solid var(--line2);background:var(--surface);color:var(--text);cursor:pointer}
.chip[aria-pressed=true]{background:var(--band);border-color:var(--band);color:#fff}
.chip .c{font-family:var(--mono);font-size:12px;opacity:.8;margin-left:4px}
input[type=search]{font:16px var(--sans);min-height:40px;padding:0 12px;border:1px solid var(--line2);border-radius:8px;background:var(--surface);color:var(--ink);flex:1 1 200px}
label.only{display:flex;align-items:center;gap:6px;font-size:14px;color:var(--text);min-height:40px}
label.only input{width:18px;height:18px;accent-color:var(--green)}
select#by{font:14px var(--sans);min-height:40px;padding:0 8px;border:1px solid var(--line2);border-radius:8px;background:var(--surface);color:var(--ink);max-width:100%}
select#by[hidden]{display:none}
:focus-visible{outline:2px solid var(--green);outline-offset:2px}
main{padding:10px 0 130px}
h2{font-size:24px;margin:36px 0 4px}
.sub{color:var(--muted);margin:0 0 10px;max-width:70ch}
h3{font-size:16px;margin:26px 0 6px;color:var(--green);font-weight:600}
.item{display:grid;grid-template-columns:76px minmax(0,1fr);gap:4px 16px;padding:16px 0;border-top:1px solid var(--line)}
.id{font:600 15px var(--mono);color:var(--ink)}
.meta{display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:13px;color:var(--muted)}
.kind{font-size:12px;font-weight:600;padding:2px 8px;border-radius:10px;background:var(--soft);color:var(--text)}
.k-ólæsilegt{background:var(--amber);color:var(--amber-ink)}.k-ósamræmi{background:var(--blue);color:var(--blue-ink)}
.q{margin:6px 0 10px;color:var(--ink);max-width:75ch}
.ans{display:flex;flex-wrap:wrap;gap:8px;align-items:flex-start}
textarea{font:16px/1.45 var(--sans);width:100%;min-height:44px;padding:9px 11px;border:1px solid var(--line2);border-radius:8px;background:var(--surface);color:var(--ink);resize:vertical}
textarea.has{border-color:var(--green);background:var(--soft)}
.quick{font:500 13px var(--sans);min-height:34px;padding:0 12px;border-radius:17px;border:1px solid var(--line2);background:none;color:var(--muted);cursor:pointer}
.quick:hover{color:var(--ink);border-color:var(--green)}
.empty{color:var(--muted);padding:30px 0}
.item.done .q{color:var(--muted)}
.svar{margin:0 0 10px;padding:10px 12px;border-left:3px solid var(--green);background:var(--soft);border-radius:0 8px 8px 0;max-width:75ch}
.svar .src{display:block;font-size:12px;font-weight:600;color:var(--green);margin-bottom:2px}
.status{font-size:12px;font-weight:600;padding:2px 8px;border-radius:10px;background:var(--green);color:var(--surface)}
.bar{position:fixed;left:0;right:0;bottom:0;z-index:6;background:var(--band);color:#fff;padding:12px 0}
.bar .wrap{display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between}
.bar b{font-family:var(--mono)}
.btn{font:600 15px var(--sans);min-height:44px;padding:0 18px;border-radius:8px;border:0;background:var(--mint);color:#142f32;cursor:pointer}
.btn.sec{background:none;border:1px solid #6f8f86;color:#fff}
dialog{max-width:680px;width:calc(100% - 32px);border:1px solid var(--line2);border-radius:12px;background:var(--surface);color:var(--ink);padding:20px}
dialog::backdrop{background:rgba(10,20,18,.5)}
dialog textarea{min-height:260px;font:14px/1.5 var(--mono)}
.row{display:flex;gap:10px;justify-content:flex-end;margin-top:12px;flex-wrap:wrap}
.note{font-size:14px;color:var(--muted)}
footer{color:var(--muted);font-size:14px;padding:20px 0 0}
@media(max-width:600px){.item{grid-template-columns:1fr}.figs{gap:18px}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
</style>
</head>
<body>
<header class="band">
  <div class="wrap">
    <div class="brand"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 27V12"/><path d="M11 27l5-15 5 15"/><path d="M9.5 8.5a9 9 0 0 1 13 0"/><path d="M6 5a14 14 0 0 1 20 0"/></svg>CQ TF · EFNISYFIRLIT</div>
    <h1>Vafaatriði sem þarf að svara</h1>
    <p class="lede">Við skráningu blaða CQ TF í <a href="__INDEX__">efnisyfirlitið</a> komu upp atriði sem aðeins fólk sem þekkir sögu félagsins getur skorið úr: ólæsilegar síður, ósamræmi í kallmerkjum, ágiskanir um höfunda og leiðréttingar á prentvillum. Hvert atriði hefur fast númer.</p>
    <div class="figs" id="figs"></div>
  </div>
</header>
<div class="wrap">
  <ol class="how">
    <li><strong>1. Skrifaðu svar</strong>í reitinn undir spurningu, eða smelltu á „Rétt“ eða „Veit ekki“. Það má sleppa því sem þú veist ekki.</li>
    <li><strong>2. Svörin geymast</strong>í þessum vafra, svo það má hætta og halda áfram seinna á sama tæki.</li>
    <li><strong>3. Sendu svörin</strong>með hnappnum „Afrita svör“ neðst. Límdu þau í tölvupóst til TF5NN.</li>
  </ol>
</div>
<nav class="tools" aria-label="Sía">
  <div class="wrap" id="tools">
    <input type="search" id="q" placeholder="Leita, t.d. TF3KB, gjaldkeri, 1980" aria-label="Leita í atriðum">
    <label class="only"><input type="checkbox" id="only"> Aðeins ósvarað</label>
    <label class="only"><input type="checkbox" id="showdone"> Sýna afgreidd <span class="c" id="ndone"></span></label>
    <select id="by" hidden aria-label="Afgreitt af"></select>
  </div>
</nav>
<main class="wrap" id="main"><p class="empty">Hleð…</p></main>
<div class="bar"><div class="wrap"><span id="count"></span><span><button class="btn" id="copy" type="button">Afrita svör</button></span></div></div>
<dialog id="dlg" aria-labelledby="dlgt">
  <h2 id="dlgt" style="margin-top:0">Svörin þín</h2>
  <p class="note" id="dlgnote">Afritaðu textann og sendu hann TF5NN í tölvupósti.</p>
  <textarea id="out" readonly></textarea>
  <div class="row"><button class="btn sec" style="color:var(--ink)" type="button" id="close">Loka</button><button class="btn" type="button" id="copy2">Afrita</button></div>
</dialog>
<footer class="wrap"></footer>
<script>
{
const ITEMS = __DATA__;
const DATE = "__DATE__";
const KEY = "cqtf-vafaatridi-v1";
const SECS = [
  ["upplys", "Þarf upplýsingar", "Ólæsilegt efni, ósamræmi í einstökum blöðum og ágiskanir við skráningu."],
  ["milli", "Ósamræmi milli blaða", "Fundið með því að bera blöðin saman: sama nafn með ólíkum kallmerkjum, eða tveir í sama embætti sama ár. Sumt eru eðlileg skipti á árinu, annað villur."],
  ["leyfi", "Líklega nýr leyfisflokkur", "Kallmerki sem eru eins nema N eða T aftast. Líklega sami maður með nýtt leyfi. Dugar að staðfesta, eða leiðrétta ef það er rangt."],
  ["leidr", "Leiðréttingar til staðfestingar", "Prentvillur sem voru leiðréttar við skráningu. Gott að einhver líti yfir."]
];
let ans = {};
try { ans = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { ans = {}; }
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(ans)); } catch (e) {} };
let sec = "all", q = "", only = false, showDone = false, by = "";
const OPEN = ITEMS.filter(it => !it.done), DONE = ITEMS.filter(it => it.done);
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fold = s => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ð/g, "d").replace(/þ/g, "th").replace(/æ/g, "ae");
ITEMS.forEach(it => { it.f = fold([it.id, it.text, it.label, it.issue, it.svar || ""].join(" ")); });
const answered = () => ITEMS.filter(it => (ans[it.id] || "").trim()).length;
const openAnswered = () => OPEN.filter(it => (ans[it.id] || "").trim()).length;
document.getElementById("ndone").textContent = "(" + DONE.length + ")";
const BY = {};
DONE.forEach(it => { const k = it.src || "Óþekkt"; BY[k] = (BY[k] || 0) + 1; });
document.getElementById("by").innerHTML = `<option value="">Allir svarendur</option>` +
  Object.keys(BY).sort().map(k => `<option value="${esc(k)}">Aðeins: ${esc(k)} (${BY[k]})</option>`).join("");

const tools = document.getElementById("tools");
const chips = [["all", "Allt"], ...SECS.map(s => [s[0], s[1]])];
tools.insertAdjacentHTML("afterbegin", chips.map(([k, l]) =>
  `<button type="button" class="chip" data-s="${k}" aria-pressed="${k === sec}">${esc(l)}<span class="c">${k === "all" ? OPEN.length : OPEN.filter(i => i.sec === k).length}</span></button>`).join(""));

function figs() {
  const n = OPEN.length, a = answered(), iss = new Set(OPEN.filter(i => i.issue).map(i => i.issue)).size;
  document.getElementById("figs").innerHTML =
    `<div class="fig"><b>${n}</b><span>opin atriði</span></div>` +
    `<div class="fig"><b>${iss}</b><span>tölublöð</span></div>` +
    `<div class="fig"><b>${DONE.length}</b><span>afgreidd</span></div>` +
    `<div class="fig"><b>${a}</b><span>svarað af þér</span></div>`;
  document.getElementById("count").innerHTML = `<b>${openAnswered()}</b> af ${n} opnum svarað` +
    (a > openAnswered() ? ` · ${a - openAnswered()} athugasemdir við afgreidd` : "") + ` · uppfært ${esc(DATE)}`;
}

function item(it) {
  const link = it.url ? ` · <a href="${esc(it.url)}" target="_blank" rel="noopener">${it.page ? "bls. " + it.page : "blaðið"} ↗</a>` : "";
  const where = it.sec === "upplys" ? "" : (it.label ? ` · ${esc(it.label)}` : "");
  const v = ans[it.id] || "";
  const svar = it.done ? `<div class="svar"><span class="src">Svar${it.src ? " · " + esc(it.src) : ""}</span>${esc(it.svar)}</div>` : "";
  const quick = it.done
    ? `<button type="button" class="quick" data-v="Svarið er rétt.">Svarið er rétt</button>`
    : `<button type="button" class="quick" data-v="Rétt eins og skráð er.">Rétt</button>
        <button type="button" class="quick" data-v="Veit ekki.">Veit ekki</button>`;
  return `<div class="item${it.done ? " done" : ""}" data-id="${esc(it.id)}">
    <div class="id">${esc(it.id)}</div>
    <div>
      <div class="meta">${it.done ? '<span class="status">Afgreitt</span>' : ""}<span class="kind k-${esc(it.kind)}">${esc(it.kind)}</span>${where}${link}</div>
      <p class="q">${it.done ? "<b>Spurning:</b> " : ""}${esc(it.text)}</p>
      ${svar}
      <div class="ans">
        <textarea rows="1" aria-label="${it.done ? "Athugasemd við" : "Svar við"} ${esc(it.id)}" placeholder="${it.done ? "Athugasemd ef svarið er rangt eða ónákvæmt" : "Svar eða athugasemd"}" class="${v.trim() ? "has" : ""}">${esc(v)}</textarea>
        ${quick}
      </div>
    </div>
  </div>`;
}

function render() {
  const fq = fold(q.trim());
  const keep = it => (showDone || !it.done) && (!showDone || !by || (it.done && (it.src || "Óþekkt") === by)) && (sec === "all" || it.sec === sec) && (!fq || fq.split(/\s+/).every(w => it.f.includes(w)))
    && (!only || !(ans[it.id] || "").trim());
  let h = "";
  for (const [k, title, sub] of SECS) {
    if (sec !== "all" && sec !== k) continue;
    const list = ITEMS.filter(it => it.sec === k && keep(it));
    if (!list.length) continue;
    h += `<h2>${esc(title)}</h2><p class="sub">${esc(sub)}</p>`;
    let cur = null;
    for (const it of list) {
      if (k === "upplys" && it.issue !== cur) { cur = it.issue; h += `<h3>${esc(it.label)}</h3>`; }
      h += item(it);
    }
  }
  document.getElementById("main").innerHTML = h || `<p class="empty">Ekkert atriði passar við leitina.</p>`;
  document.querySelectorAll("textarea").forEach(grow);
}
function grow(t) { t.style.height = "auto"; t.style.height = Math.max(44, t.scrollHeight + 2) + "px"; }

function setAns(id, v, ta) {
  if (v.trim()) ans[id] = v; else delete ans[id];
  save(); figs();
  if (ta) ta.classList.toggle("has", !!v.trim());
}
document.getElementById("main").addEventListener("input", e => {
  const ta = e.target.closest("textarea"); if (!ta) return;
  grow(ta); setAns(ta.closest(".item").dataset.id, ta.value, ta);
});
document.getElementById("main").addEventListener("click", e => {
  const b = e.target.closest(".quick"); if (!b) return;
  const ta = b.closest(".item").querySelector("textarea");
  ta.value = ta.value.trim() ? ta.value.trim() + " " + b.dataset.v : b.dataset.v;
  grow(ta); setAns(b.closest(".item").dataset.id, ta.value, ta); ta.focus();
});
tools.addEventListener("click", e => {
  const c = e.target.closest(".chip"); if (!c) return;
  sec = c.dataset.s;
  tools.querySelectorAll(".chip").forEach(x => x.setAttribute("aria-pressed", String(x === c)));
  render();
});
document.getElementById("q").addEventListener("input", e => { q = e.target.value; render(); });
document.getElementById("only").addEventListener("change", e => { only = e.target.checked; render(); });
document.getElementById("showdone").addEventListener("change", e => {
  showDone = e.target.checked;
  const b = document.getElementById("by"); b.hidden = !showDone; if (!showDone) { b.value = ""; by = ""; }
  render();
});
document.getElementById("by").addEventListener("change", e => { by = e.target.value; render(); });

function compile() {
  const done = ITEMS.filter(it => (ans[it.id] || "").trim()).sort((a, b) => a.n - b.n);
  if (!done.length) return "";
  return `Svör við vafaatriðum í efnisyfirliti CQ TF (listi frá ${DATE})\n\n` + done.map(it =>
    `${it.id}${it.issue ? " (" + it.issue + (it.page ? ", bls. " + it.page : "") + ")" : ""}${it.done ? " [athugasemd við afgreitt svar]" : ""}: ${ans[it.id].trim()}`).join("\n\n") + "\n";
}
const dlg = document.getElementById("dlg"), out = document.getElementById("out"), note = document.getElementById("dlgnote");
async function copyText(t) {
  try { await navigator.clipboard.writeText(t); note.textContent = "Afritað. Límdu textann í tölvupóst til TF5NN."; }
  catch (e) { out.focus(); out.select(); note.textContent = "Ekki tókst að afrita sjálfkrafa. Textinn er valinn: ýttu á Ctrl+C (eða Cmd+C) og límdu hann í tölvupóst til TF5NN."; }
}
document.getElementById("copy").addEventListener("click", () => {
  const t = compile();
  out.value = t || "Engin svör enn. Skrifaðu svar í reitinn undir einhverri spurningu.";
  note.textContent = "Afritaðu textann og sendu hann TF5NN í tölvupósti.";
  if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", "");
  if (t) copyText(t);
});
document.getElementById("copy2").addEventListener("click", () => { if (out.value) copyText(out.value); });
document.getElementById("close").addEventListener("click", () => dlg.close ? dlg.close() : dlg.removeAttribute("open"));

document.querySelector("footer").innerHTML = `Atriðanúmerin (V-001 …) breytast aldrei, svo það má líka vísa í þau í venjulegum pósti. Listinn er uppfærður eftir því sem fleiri blöð eru skráð og svör berast. <a href="${esc("__INDEX__")}">Efnisyfirlit CQ TF</a>`;
figs(); render();
}
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
