/* CQ TF efnisyfirlit: a small single-page app with hash routes and no dependencies.
   Data: data/cqtf.json (built by scripts/build.py). */
'use strict';

const $main = document.getElementById('main');
let D = null;            // the data
let IDX = null;          // per-article folded search text per field
const ISS = {};          // issue id -> issue

const TYPE_LABEL = {
  'leiðari': 'Leiðari', 'félagsstarf': 'Félagsstarf', 'tækni': 'Tækni', 'keppnir': 'Keppnir',
  'dx': 'DX', 'viðtal': 'Viðtal', 'saga': 'Saga', 'minning': 'Minning', 'reglur': 'Reglur og leyfi',
  'námskeið': 'Námskeið', 'frásögn': 'Frásögn', 'tilkynning': 'Tilkynning', 'annað': 'Annað',
};
const FIELDS = [
  ['all', 'Allt'], ['title', 'Titill'], ['author', 'Höfundur'], ['mentioned', 'Nefnd(ur)'],
  ['call', 'Kallmerki'], ['tags', 'Efnisorð'], ['summary', 'Samantekt'],
];
const WEIGHT = { title: 6, author: 5, tags: 3, call: 2, mentioned: 2, summary: 1 };
const MONTHS = ['janúar', 'febrúar', 'mars', 'apríl', 'maí', 'júní', 'júlí', 'ágúst', 'september', 'október', 'nóvember', 'desember'];
const ROLE = { 'höfundur': '', 'þýðandi': 'þýð.', 'ljósmyndir': 'myndir', 'samantekt': 'samantekt' };

/* ─── helpers ─── */
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
function fold(s) {
  return String(s || '').toLowerCase().replace(/þ/g, 'th').replace(/ð/g, 'd').replace(/æ/g, 'ae').replace(/ö/g, 'o')
    .normalize('NFKD').replace(/[̀-ͯ]/g, '');
}
const num = n => n.toLocaleString('is-IS');
function plural(n, one, many) { return `${num(n)} ${n % 10 === 1 && n % 100 !== 11 ? one : many}`; }
function personName(k) { const p = D.people[k]; return p ? (p.n[0] || null) : null; }
function personLink(k, cls = '') {
  const p = D.people[k]; if (!p) return '';
  const name = p.n[0], call = p.c;
  const inner = name ? `${esc(name)}${call ? ` <span class="call">${esc(call)}</span>` : ''}` : `<span class="call">${esc(call)}</span>`;
  return `<a class="person ${cls}" href="#/p/${encodeURIComponent(k)}">${inner}</a>`;
}
/* Útvarpstíðindi 1946–1947 (src "ut"): the club's column before CQ TF, on Tímarit.is; always labelled as such */
const isUt = iss => iss.src === 'ut';
const cqIssues = () => D.issues.filter(i => !isUt(i));
const UT_BADGE = `<span class="src-badge" title="Ekki úr CQ TF: þáttur ÍRA í Útvarpstíðindum 1946–1947, síðurnar eru á Tímarit.is">Útvarpstíðindi · Tímarit.is</span>`;
function timaritPage(iss, p) { return `https://timarit.is/page/${iss.tp[1] + p - iss.tp[0]}`; }
function pageRanges(pl) {
  const out = []; let s = pl[0];
  pl.forEach((p, i) => { if (pl[i + 1] !== p + 1) { out.push(s === p ? `${s}` : `${s}–${p}`); s = pl[i + 1]; } });
  return out.join(', ');
}
function pdfLink(a) { const iss = ISS[a.i]; return isUt(iss) ? timaritPage(iss, a.p[0]) : `${iss.url}#page=${a.p[0]}`; }
function issueShort(iss) {
  return `${iss.year} · ${iss.no}. tbl.`;
}
function issueTitle(iss) { return `${iss.series}, ${iss.vol}. árg. ${iss.year}, ${iss.no}. tbl.`; }
function cover(iss, extra = '') {
  if (isUt(iss)) return `<a class="cover" href="#/blad/${iss.id}"><span class="ut-tile">Útvarps&shy;tíðindi<small>Þáttur ÍRA</small></span><b>${esc(issueShort(iss))}</b>${extra}</a>`;
  return `<a class="cover" href="#/blad/${iss.id}"><img loading="lazy" src="covers/${iss.id}.jpg" alt="Forsíða ${esc(issueTitle(iss))}"><b>${esc(issueShort(iss))}</b>${extra}</a>`;
}
function shuffle(arr) { for (let i = arr.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [arr[i], arr[j]] = [arr[j], arr[i]]; } return arr; }

/* ─── officials (embætti) ─── */
const cap = s => s ? s[0].toUpperCase() + s.slice(1) : s;
function officeLabel(role, text) { return cap(role === 'annað' ? text : role); }
function termText(t) {   // t = [role, role_text, from, to]
  const yrs = t[0] === 'heiðursfélagi' ? `frá ${t[2]}` : t[2] === t[3] ? `${t[2]}` : `${t[2]}–${t[3]}`;
  return `${esc(officeLabel(t[0], t[1]))} <span class="yrs">${yrs}</span>`;
}
function officeBanner(k) {
  const terms = (D.off || {})[k];
  if (!terms || !terms.length) return '';
  return `<div class="office-banner"><span class="ob-label">Í ÍRA</span><span class="ob-terms">${terms.map(termText).join('<span class="sep"> · </span>')}</span></div>`;
}
function personMatches(st) {
  // people the query names (callsign or every word a name prefix) → shown as small cards above the results
  if (!['all', 'author', 'mentioned', 'call'].includes(st.f)) return [];
  const q = fold(st.q.replace(/"/g, '').trim());
  if (q.length < 3) return [];
  const words = q.split(/\s+/);
  const out = [];
  for (const [k, p] of Object.entries(D.people)) {
    const call = fold(p.c || '');
    let score = 0;
    if (call && call === q) score = 3;
    else if (words.length > 1 || !/\d/.test(q)) {
      const nameWords = fold(p.n.join(' ')).split(/\s+/);
      if (words.every(w => nameWords.some(n => n.startsWith(w)))) score = words.length > 1 ? 2 : 1;
    }
    if (score) out.push([k, p, score + ((D.off || {})[k] ? 0.5 : 0), p.a.length * 3 + p.m.length]);
  }
  out.sort((a, b) => b[2] - a[2] || b[3] - a[3]);
  const best = out.filter(x => x[2] >= 2 || (D.off || {})[x[0]]);   // single-word name hits only if they held an office
  return best.slice(0, 3);
}
function personCards(st) {
  const m = personMatches(st);
  if (!m.length) return '';
  return `<div class="pcards">${m.map(([k, p]) => `<div class="pcard">${personLink(k)}
      <span class="pc-meta">${p.a.length ? plural(p.a.length, 'grein skrifuð', 'greinar skrifaðar') + ' · ' : ''}nefnd(ur) í ${p.m.length}</span>
      ${officeBanner(k)}</div>`).join('')}</div>`;
}

/* ─── search ─── */
function buildIndex() {
  IDX = D.articles.map(a => {
    const auth = a.a.map(x => [x[0], x[1], personName(x[3]), D.people[x[3]]?.c].join(' ')).join(' ');
    const ment = a.m.map(k => { const p = D.people[k]; return p ? p.n.join(' ') + ' ' + (p.c || '') : ''; }).join(' ');
    return {
      title: ' ' + fold(a.t), author: ' ' + fold(auth), mentioned: ' ' + fold(ment),
      call: ' ' + fold(a.c.join(' ')), tags: ' ' + fold(a.g.join(' ')), summary: ' ' + fold(a.s),
    };
  });
}
function parseQuery(q) {
  // "orð í gæsalöppum" = phrase; other words = prefix of a word
  const terms = [];
  String(q).replace(/"([^"]+)"|(\S+)/g, (_, ph, w) => { const t = fold(ph || w).trim(); if (t) terms.push(t); });
  return terms;
}
function search(st) {
  const terms = parseQuery(st.q);
  const fields = st.f === 'all' ? Object.keys(WEIGHT) : [st.f];
  const res = [];
  for (let i = 0; i < D.articles.length; i++) {
    const a = D.articles[i], y = ISS[a.i].year;
    if (st.from && y < st.from) continue;
    if (st.to && y > st.to) continue;
    if (st.t.length && !st.t.includes(a.y)) continue;
    let score = 0, ok = true;
    for (const t of terms) {
      let best = 0; const needle = ' ' + t;
      for (const f of fields) {
        const hay = IDX[i][f];
        if (hay.includes(needle)) best = Math.max(best, WEIGHT[f] * 2);
        else if (t.length >= 3 && hay.includes(t)) best = Math.max(best, WEIGHT[f]);
      }
      if (!best) { ok = false; break; }
      score += best;
    }
    if (ok) res.push([i, score]);
  }
  if (st.s === 'new') res.sort((x, y) => y[0] - x[0]);
  else if (st.s === 'old') res.sort((x, y) => x[0] - y[0]);
  else res.sort((x, y) => y[1] - x[1] || y[0] - x[0]);
  return res.map(r => r[0]);
}
function highlight(text, terms) {
  let h = esc(text);
  if (!terms.length) return h;
  // highlight word-starts matching a term, comparing folded forms
  const words = h.split(/(\s+|[„“"()\-–,.:;!?])/);
  return words.map(w => {
    const fw = fold(w);
    return terms.some(t => t.length >= 2 && fw.startsWith(t.split(' ')[0])) && /\S/.test(w) ? `<mark>${w}</mark>` : w;
  }).join('');
}

/* ─── article card ─── */
function artCard(idx, terms = [], open = false) {
  const a = D.articles[idx], iss = ISS[a.i];
  const authors = a.a.map(x => {
    const r = ROLE[x[2]] ? ` <span class="role">(${ROLE[x[2]]})</span>` : '';
    return personLink(x[3]) + r;
  }).join(', ');
  const page = a.pp ?? a.p[0];
  const more = `
    <div class="more" ${open ? '' : 'hidden'}>
      ${a.m.length ? `<div><b>Nefnd:</b> ${a.m.map(k => personLink(k)).join(', ')}</div>` : ''}
      ${a.c.length ? `<div><b>Kallmerki:</b> ${a.c.map(c => D.people[c] ? `<a class="call" href="#/p/${encodeURIComponent(c)}">${esc(c)}</a>` : `<span class="call">${esc(c)}</span>`).join(' ')}</div>` : ''}
      ${a.g.length ? `<div class="tags">${a.g.map(g => `<a class="tag" href="#/?f=tags&q=${encodeURIComponent('"' + g + '"')}">${esc(g)}</a>`).join('')}</div>` : ''}
    </div>`;
  const hasMore = a.m.length || a.c.length || a.g.length;
  return `<article class="art" data-i="${idx}">
    <div class="art-top"><span class="type t-${esc(a.y)}">${esc(TYPE_LABEL[a.y] || a.y)}</span>${isUt(iss) ? UT_BADGE : ''}
      <a class="where" href="#/blad/${iss.id}">${esc(issueTitle(iss))} · bls. ${page}</a></div>
    <h3>${a.ti ? `<span class="inferred" title="Titill saminn fyrir efnisskrána">${highlight(a.t, terms)}</span>` : highlight(a.t, terms)}</h3>
    ${authors ? `<div class="by">${authors}</div>` : ''}
    <p class="sum">${highlight(a.s, terms)}</p>
    ${more}
    <div class="actions">
      <a class="button button-quiet" href="${esc(pdfLink(a))}" target="_blank" rel="noopener">${isUt(iss) ? 'Opna á Tímarit.is, bls.' : 'Opna blaðið á bls.'} ${a.p[0]} ↗</a>
      ${hasMore ? `<button class="linkish toggle" type="button">${open ? 'Fela' : `Fólk, kallmerki og efnisorð (${a.m.length + a.c.length})`}</button>` : ''}
    </div>
  </article>`;
}
$main.addEventListener('click', e => {
  const b = e.target.closest('.toggle'); if (!b) return;
  const card = b.closest('.art'), more = card.querySelector('.more');
  more.hidden = !more.hidden;
  const a = D.articles[+card.dataset.i];
  b.textContent = more.hidden ? `Fólk, kallmerki og efnisorð (${a.m.length + a.c.length})` : 'Fela';
});

/* ─── routes ─── */
function parseHash() {
  const h = location.hash.slice(1) || '/';
  const [path, qs] = h.split('?');
  return { path: path.split('/').filter(Boolean).map(decodeURIComponent), params: new URLSearchParams(qs || '') };
}
function setNav(name) {
  document.querySelectorAll('.site-nav a').forEach(a => a.toggleAttribute('aria-current', a.dataset.nav === name) || a.setAttribute('aria-current', a.dataset.nav === name ? 'page' : ''));
  document.querySelectorAll('.site-nav a').forEach(a => { if (a.dataset.nav !== name) a.removeAttribute('aria-current'); });
}
function route() {
  const { path, params } = parseHash();
  const [p0, p1] = path;
  if (!p0) return viewSearch(params);
  if (p0 === 'blod') return viewIssues();
  if (p0 === 'blad' && ISS[p1]) return viewIssue(ISS[p1]);
  if (p0 === 'folk') return viewPeople(params);
  if (p0 === 'p' && D.people[p1]) return viewPerson(p1);
  if (p0 === 'stjorn') return viewBoards();
  if (p0 === 'um') return viewAbout();
  $main.innerHTML = `<p class="empty">Síðan fannst ekki. <a href="#/">Fara á forsíðu</a></p>`;
}

/* ─── search / front page ─── */
let lastRenderKey = '';
function stateFrom(params) {
  return {
    q: params.get('q') || '', f: params.get('f') || 'all',
    from: +params.get('fra') || 0, to: +params.get('til') || 0,
    t: (params.get('teg') || '').split(',').filter(Boolean), s: params.get('rod') || 'best',
    n: +params.get('n') || 40,
  };
}
function stateToHash(st) {
  const p = new URLSearchParams();
  if (st.q) p.set('q', st.q);
  if (st.f !== 'all') p.set('f', st.f);
  if (st.from) p.set('fra', st.from);
  if (st.to) p.set('til', st.to);
  if (st.t.length) p.set('teg', st.t.join(','));
  if (st.s !== 'best') p.set('rod', st.s);
  const s = p.toString();
  return '#/' + (s ? '?' + s : '');
}
function isActive(st) { return st.q.trim() || st.from || st.to || st.t.length; }

function viewSearch(params) {
  setNav('leit');
  const st = stateFrom(params);
  const years = D.issues.map(i => i.year), y0 = Math.min(...years), y1 = Math.max(...years);
  const cy = cqIssues().map(i => i.year), ut = D.issues.filter(isUt).map(i => i.year);
  if (!document.getElementById('searchform')) {
    $main.innerHTML = `
      <section class="hero">
        <h1>Efnisyfirlit CQ TF</h1>
        <p class="lede">Leitaðu í greinum úr fréttabréfi Íslenskra radíóamatöra frá ${Math.min(...cy)} til ${Math.max(...cy)}${ut.length ? ` og í þætti félagsins í Útvarpstíðindum ${Math.min(...ut)}–${Math.max(...ut)}` : ''}: eftir titli, höfundi, fólki sem kemur við sögu, kallmerkjum eða efni.</p>
      </section>
      <form id="searchform" class="search" role="search" autocomplete="off">
        <div class="search-row">
          <input id="q" type="search" placeholder="Leita, t.d. loftnet, TF3IRA, refaveiðar, Vestmannaeyjar…" aria-label="Leitarorð">
          <select id="f" aria-label="Leita í">${FIELDS.map(([v, l]) => `<option value="${v}">${l}</option>`).join('')}</select>
        </div>
        <div class="filters">
          <label>Frá ár <input id="fra" type="number" min="${y0}" max="${y1}" placeholder="${y0}"></label>
          <label>til <input id="til" type="number" min="${y0}" max="${y1}" placeholder="${y1}"></label>
          <label>Röðun <select id="rod"><option value="best">Best samsvörun</option><option value="new">Nýjast fyrst</option><option value="old">Elst fyrst</option></select></label>
          <button type="button" class="linkish" id="clear">Hreinsa</button>
        </div>
        <div class="chips" id="types" aria-label="Tegund efnis">${D.types.map(t => `<button type="button" class="chip" data-t="${t}" aria-pressed="false">${TYPE_LABEL[t]}</button>`).join('')}</div>
      </form>
      <div id="out"></div>`;
    const form = document.getElementById('searchform');
    let timer;
    const push = () => {
      const s = readForm();
      const h = stateToHash(s);
      if (h !== location.hash) history.replaceState(null, '', h);
      renderResults(s);
    };
    form.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(push, 140); });
    form.addEventListener('submit', e => { e.preventDefault(); push(); });
    form.addEventListener('click', e => {
      const c = e.target.closest('.chip');
      if (c) { c.setAttribute('aria-pressed', c.getAttribute('aria-pressed') === 'true' ? 'false' : 'true'); push(); }
      if (e.target.id === 'clear') { form.reset(); form.querySelectorAll('.chip').forEach(c => c.setAttribute('aria-pressed', 'false')); push(); document.getElementById('q').focus(); }
    });
  }
  writeForm(st);
  renderResults(st);
  if (!st.q && window.innerWidth > 860) document.getElementById('q').focus({ preventScroll: true });
}
function readForm() {
  return {
    q: document.getElementById('q').value, f: document.getElementById('f').value,
    from: +document.getElementById('fra').value || 0, to: +document.getElementById('til').value || 0,
    t: [...document.querySelectorAll('#types .chip[aria-pressed=true]')].map(c => c.dataset.t),
    s: document.getElementById('rod').value, n: 40,
  };
}
function writeForm(st) {
  const q = document.getElementById('q');
  if (q.value !== st.q) q.value = st.q;
  document.getElementById('f').value = st.f;
  document.getElementById('fra').value = st.from || '';
  document.getElementById('til').value = st.to || '';
  document.getElementById('rod').value = st.s;
  document.querySelectorAll('#types .chip').forEach(c => c.setAttribute('aria-pressed', st.t.includes(c.dataset.t) ? 'true' : 'false'));
}
function renderResults(st, keep = false) {
  const out = document.getElementById('out');
  if (!isActive(st)) { renderFront(out); return; }
  const hits = search(st), terms = parseQuery(st.q);
  out.innerHTML = `
    ${personCards(st)}
    ${histogram(hits, st)}
    <div class="result-head"><span>${hits.length ? plural(hits.length, 'grein fannst', 'greinar fundust') : 'Ekkert fannst'}</span>
      ${st.from || st.to ? `<span>Ár: ${st.from || '…'}–${st.to || '…'}</span>` : ''}</div>
    <div class="arts">${hits.slice(0, st.n).map(i => artCard(i, terms)).join('')}</div>
    ${hits.length > st.n ? `<p style="margin-top:14px"><button class="button button-quiet" id="moreres">Sýna fleiri (${num(hits.length - st.n)} eftir)</button></p>` : ''}
    ${!hits.length ? `<p class="empty">Prófaðu annað orð, styttra orð (leitin finnur orð sem <em>byrja</em> á leitarorðinu) eða leitaðu í „Allt“.</p>` : ''}`;
  const more = document.getElementById('moreres');
  if (more) more.onclick = () => { st.n += 60; renderResults(st, true); };
  out.querySelectorAll('.hist rect[data-y]').forEach(r => r.addEventListener('click', () => {
    const y = +r.dataset.y; document.getElementById('fra').value = y; document.getElementById('til').value = y;
    document.getElementById('searchform').dispatchEvent(new Event('input'));
  }));
}
function histogram(hits, st) {
  const years = D.issues.map(i => i.year), y0 = Math.min(...years), y1 = Math.max(...years);
  const c = {}; hits.forEach(i => { const y = ISS[D.articles[i].i].year; c[y] = (c[y] || 0) + 1; });
  const max = Math.max(1, ...Object.values(c)), n = y1 - y0 + 1, W = 1000, H = 60, bw = W / n;
  let bars = '';
  for (let y = y0; y <= y1; y++) {
    const v = c[y] || 0, h = v ? Math.max(3, (v / max) * (H - 4)) : 0, x = (y - y0) * bw;
    bars += `<g><title>${y}: ${v}</title><rect class="bg" x="${x}" y="0" width="${bw}" height="${H}" data-y="${y}"></rect>${v ? `<rect x="${x + 1}" y="${H - h}" width="${Math.max(1, bw - 2)}" height="${h}" data-y="${y}"></rect>` : ''}</g>`;
  }
  const ticks = [];
  for (let y = Math.ceil(y0 / 10) * 10; y <= y1; y += 10) ticks.push(`<text class="axis" x="${(y - y0) * bw + bw / 2}" y="${H + 12}" text-anchor="middle">${y}</text>`);
  return `<div class="hist" title="Fjöldi greina eftir árum. Smelltu á ár til að sía."><svg viewBox="0 0 ${W} ${H + 14}" preserveAspectRatio="none">${bars}${ticks.join('')}</svg></div>`;
}

function renderFront(out) {
  const cq = cqIssues(), done = cq.filter(i => i.done);
  const latest = [...done].reverse()[0];
  const nowY = new Date().getFullYear();
  const ago = [50, 40, 25, 10].map(n => [n, cq.filter(i => i.year === nowY - n)]).filter(x => x[1].length);
  const authors = Object.entries(D.people).filter(([, p]) => p.a.length).sort((a, b) => b[1].a.length - a[1].a.length).slice(0, 10);
  const tagc = {}; D.articles.forEach(a => a.g.forEach(g => { tagc[g] = (tagc[g] || 0) + 1; }));
  const toptags = Object.entries(tagc).sort((a, b) => b[1] - a[1]).slice(0, 28);
  const nPeople = Object.keys(D.people).length;
  out.innerHTML = `
    <div class="stats"><span><b>${num(cq.length)}</b>tölublöð</span><span><b>${num(D.articles.length)}</b>greinar</span><span><b>${num(nPeople)}</b>manns og kallmerki</span>
      ${done.length < cq.length ? `<span>(${done.length} blöð skráð enn sem komið er)</span>` : ''}</div>
    <div class="front">
      <section class="panel">
        ${latest ? `<div class="panel-head"><h2>Nýjasta blaðið</h2><a class="label" href="#/blod">Öll blöð →</a></div>
        <div class="latest">${cover(latest)}
          <div><h3 style="margin-bottom:8px"><a href="#/blad/${latest.id}">${esc(issueTitle(latest))}</a></h3>
          <ul class="toc">${toc(latest, 12)}</ul></div></div>` : ''}
        <div class="panel-head" style="margin-top:14px"><h2>Úr safninu</h2><button class="linkish" id="reshuffle">Sýna aðrar</button></div>
        <div class="arts" id="random"></div>
      </section>
      <aside class="panel">
        ${ago.length ? `<h2>Úr gömlum blöðum</h2><div class="ago">${ago.map(([n, iss]) => cover(iss[0], `<span>fyrir ${n} árum</span>`)).join('')}</div>` : ''}
        <h2 style="margin-top:10px">Afkastamestu höfundar</h2>
        <ol class="topauthors">${authors.map(([k, p]) => `<li>${personLink(k)}<span class="n">${p.a.length}</span></li>`).join('')}</ol>
        <h2 style="margin-top:10px">Algeng efnisorð</h2>
        <div class="tags">${toptags.map(([t, n]) => `<a class="tag" href="#/?f=tags&q=${encodeURIComponent('"' + t + '"')}">${esc(t)} <span>${n}</span></a>`).join('')}</div>
      </aside>
    </div>`;
  const rnd = () => {
    const pool = D.articles.map((a, i) => i).filter(i => D.articles[i].s.length > 80 && D.articles[i].y !== 'tilkynning');
    document.getElementById('random').innerHTML = shuffle(pool).slice(0, 3).map(i => artCard(i)).join('');
  };
  rnd();
  document.getElementById('reshuffle').onclick = rnd;
}
function toc(iss, limit = 999) {
  const [s, e] = iss.arts, items = [];
  for (let i = s; i < e && items.length < limit; i++) {
    const a = D.articles[i];
    items.push(`<li><span class="pg">${a.pp ?? a.p[0]}</span><a href="${esc(pdfLink(a))}" target="_blank" rel="noopener">${esc(a.t)}</a></li>`);
  }
  if (e - s > limit) items.push(`<li><span class="pg"></span><a href="#/blad/${iss.id}">…og ${e - s - limit} í viðbót</a></li>`);
  return items.join('');
}

/* ─── issues ─── */
function viewIssues() {
  setNav('blod');
  const dec = {}, cq = cqIssues(), ut = D.issues.filter(isUt);
  cq.forEach(i => { const d = Math.floor(i.year / 10) * 10; (dec[d] = dec[d] || []).push(i); });
  $main.innerHTML = `<h1>Tölublöð</h1><p class="lede">Öll ${cq.length} tölublöð CQ TF sem eru aðgengileg á vef ÍRA. Smelltu á blað til að sjá efni þess.</p>
    ${Object.keys(dec).sort((a, b) => b - a).map(d => `<section class="decade"><h2>${d}–${+d + 9}</h2>
      <div class="grid-covers">${dec[d].slice().reverse().map(i => cover(i, `<span>${esc(i.date || i.series)}</span>`)).join('')}</div></section>`).join('')}
    ${ut.length ? `<section class="decade"><h2>Fyrir daga CQ TF: Útvarpstíðindi ${ut[0].year}–${ut[ut.length - 1].year}</h2>
      <p class="prov">${esc(ut[0].prov)}</p>
      <div class="grid-covers">${ut.slice().reverse().map(i => cover(i, `<span>${esc(i.date || '')}</span>`)).join('')}</div></section>` : ''}`;
  window.scrollTo(0, 0);
}
function viewIssue(iss) {
  setNav('blod');
  const [s, e] = iss.arts;
  const idx = []; for (let i = s; i < e; i++) idx.push(i);
  const pos = D.issues.indexOf(iss), prev = D.issues[pos - 1], next = D.issues[pos + 1];
  const ed = iss.editors.map(p => esc(p.name || '') + (p.callsign ? ` <span class="call">${esc(p.callsign)}</span>` : '')).join(', ');
  $main.innerHTML = `
    <p class="crumb"><a href="#/blod">Öll tölublöð</a></p>
    <div class="issue-head">
      ${isUt(iss) ? `<span class="ut-tile cover-big">Útvarps&shy;tíðindi<small>Þáttur ÍRA</small></span>` : `<img class="cover-big" src="covers/${iss.id}.jpg" alt="Forsíða" style="width:100%;border-radius:4px;border:1px solid var(--line)">`}
      <div>
        <h1>${esc(issueTitle(iss))}</h1>
        ${isUt(iss) ? `<p>${UT_BADGE}</p><p class="prov">${esc(iss.prov)}</p>` : ''}
        <dl>
          ${iss.date ? `<dt>Dagsetning</dt><dd>${esc(iss.date)}</dd>` : iss.month ? `<dt>Mánuður</dt><dd>${MONTHS[iss.month - 1]} ${iss.year}</dd>` : ''}
          ${ed ? `<dt>Ritstjórn</dt><dd>${ed}</dd>` : ''}
          <dt>Síður</dt><dd>${isUt(iss) ? `bls. ${pageRanges(iss.pl)}` : iss.pages}</dd>
          <dt>Greinar</dt><dd>${e - s}</dd>
        </dl>
        <p style="display:flex;gap:8px;flex-wrap:wrap">
          <a class="button" href="${esc(iss.url)}" target="_blank" rel="noopener">${isUt(iss) ? 'Opna á Tímarit.is' : 'Opna blaðið (PDF)'} ↗</a>
          ${prev ? `<a class="button button-quiet" href="#/blad/${prev.id}">← ${esc(issueShort(prev))}</a>` : ''}
          ${next ? `<a class="button button-quiet" href="#/blad/${next.id}">${esc(issueShort(next))} →</a>` : ''}
        </p>
      </div>
    </div>
    ${iss.done ? '' : `<p class="notdone">Þetta blað hefur ekki verið skráð enn.</p>`}
    <div class="arts">${idx.map(i => artCard(i)).join('')}</div>`;
  window.scrollTo(0, 0);
}

/* ─── people ─── */
function viewPeople(params) {
  setNav('folk');
  const q = params.get('q') || '';
  const all = Object.entries(D.people).map(([k, p]) => [k, p, p.a.length * 3 + p.m.length]);
  all.sort((a, b) => b[2] - a[2]);
  $main.innerHTML = `<h1>Fólk og kallmerki</h1>
    <p class="lede">Allir sem skrifa í blaðið eða eru nefndir í því, ${plural(all.length, 'færsla', 'færslur')}. Tölurnar sýna greinar sem viðkomandi skrifaði / er nefnd(ur) í.</p>
    <form class="search" style="margin:16px 0" onsubmit="return false"><div class="search-row"><input id="pq" type="search" placeholder="Nafn eða kallmerki…" value="${esc(q)}" aria-label="Leita að fólki"></div></form>
    <ul class="people-list" id="plist"></ul>`;
  const draw = () => {
    const t = fold(document.getElementById('pq').value.trim());
    const rows = all.filter(([k, p]) => !t || fold(p.n.join(' ') + ' ' + (p.c || '')).split(/\s+/).some(w => w.startsWith(t)) || fold(p.n.join(' ')).includes(t)).slice(0, 600);
    document.getElementById('plist').innerHTML = rows.map(([k, p]) => `<li>${personLink(k)}<span class="n" title="Skrifaði ${p.a.length} · nefnd(ur) í ${p.m.length}">${p.a.length} / ${p.m.length}</span></li>`).join('') || '<li class="empty">Enginn fannst.</li>';
  };
  document.getElementById('pq').addEventListener('input', draw);
  draw();
}
function viewPerson(k) {
  setNav('folk');
  const p = D.people[k];
  const years = [...p.a, ...p.m].map(i => ISS[D.articles[i].i].year);
  const span = years.length ? `${Math.min(...years)}–${Math.max(...years)}` : '';
  const mentionedOnly = p.m.filter(i => !p.a.includes(i));
  $main.innerHTML = `
    <p class="crumb"><a href="#/folk">Fólk og kallmerki</a></p>
    <div class="person-head">
      <h1>${esc(p.n[0] || p.c)} ${p.c && p.n[0] ? `<span class="call">${esc(p.c)}</span>` : ''}</h1>
      ${officeBanner(k)}
      ${p.n.length > 1 ? `<p class="aka">Einnig skráð sem: ${p.n.slice(1).map(esc).join(', ')}</p>` : ''}
      <p class="lede">${p.a.length ? plural(p.a.length, 'grein skrifuð', 'greinar skrifaðar') + ', ' : ''}nefnd(ur) í ${plural(mentionedOnly.length, 'grein', 'greinum')}${span ? `, ${span}` : ''}.
        <a href="#/?q=${encodeURIComponent(p.c || '"' + (p.n[0] || '') + '"')}">Leita víðar →</a></p>
    </div>
    ${p.a.length ? `<h2 class="section-title">Skrifaði</h2><div class="arts">${p.a.slice().reverse().map(i => artCard(i)).join('')}</div>` : ''}
    ${mentionedOnly.length ? `<h2 class="section-title">Nefnd(ur) í</h2><div class="arts">${mentionedOnly.slice().reverse().map(i => artCard(i)).join('')}</div>` : ''}`;
  window.scrollTo(0, 0);
}

/* ─── boards / officials history ─── */
function viewBoards() {
  setNav('stjorn');
  const years = Object.keys(D.boards || {}).map(Number).sort((a, b) => b - a);
  const block = y => {
    const rows = D.boards[y];
    const groups = [];
    for (const [role, text, k] of rows) {
      const label = officeLabel(role, text);
      const g = groups.find(x => x[0] === label);
      if (g) g[1].push(k); else groups.push([label, [k]]);
    }
    const src = (D.bsrc || {})[y];
    return `<section class="board" id="ar-${y}"><h2>${y}</h2>${src ? `<p class="board-src">Heimild: ${esc(src.join(' og '))}</p>` : ''}<dl>${groups.map(([label, ks]) =>
      `<dt>${esc(label)}</dt><dd>${ks.map(k => personLink(k)).join(', ')}</dd>`).join('')}</dl></section>`;
  };
  $main.innerHTML = `<h1>Stjórnir og embætti ÍRA</h1>
    <p class="lede">Formenn, stjórnir, ritstjórar og önnur embætti félagsins eins og þau koma fram í CQ TF: í haus blaðanna, fundargerðum aðalfunda og öðrum greinum${D.issues.some(isUt) ? ', og fyrir 1964 í þætti félagsins í Útvarpstíðindum 1946–1947 (merkt sérstaklega)' : ''}. Listinn er aðeins eins heill og blöðin sem búið er að skrá${cqIssues().some(i => !i.done) ? ` (${cqIssues().filter(i => i.done).length} af ${cqIssues().length})` : ''}.</p>
    ${years.length ? `<p class="year-jump">${years.map(y => `<a href="#/stjorn" data-y="${y}">${y}</a>`).join(' ')}</p>
    <div class="boards">${years.map(block).join('')}</div>` : '<p class="empty">Engin embætti skráð enn.</p>'}`;
  $main.querySelectorAll('.year-jump a').forEach(a => a.addEventListener('click', e => {
    e.preventDefault(); document.getElementById('ar-' + a.dataset.y).scrollIntoView({ behavior: 'smooth' });
  }));
  window.scrollTo(0, 0);
}

/* ─── about ─── */
function viewAbout() {
  setNav('um');
  $main.innerHTML = `<div class="prose">
    <h1>Um efnisyfirlitið</h1>
    <p><a href="https://www.ira.is/cq-tf/">CQ TF</a> er fréttabréf Íslenskra radíóamatöra (ÍRA) og hefur komið út frá 1964, fyrst sem <em>CQ TF de IRA</em>. Þetta efnisyfirlit gerir hægt að leita í efni allra ${cqIssues().length} tölublaðanna sem eru aðgengileg á vef félagsins.</p>
    <p>Fyrir hverja grein er skráður titill, stutt samantekt, höfundur (nafn og kallmerki), fólk og kallmerki sem nefnd eru, efnisorð, tölublað og blaðsíða. Hlekkir opna PDF-skjalið á vef ÍRA á réttri síðu. Blöðin sjálf eru ekki geymd hér.</p>
    ${D.issues.some(isUt) ? `<h2>Þáttur ÍRA í Útvarpstíðindum 1946–1947</h2>
    <p>Áður en CQ TF kom til hafði félagið eigin þátt í <em>Útvarpstíðindum</em>, frá september 1946 til maí 1947 („Félag radíóamatöra“). Þau ${D.issues.filter(isUt).length} tölublöð eru líka í skránni, merkt <span class="src-badge">Útvarpstíðindi · Tímarit.is</span>, og hlekkir þeirra opna síðurnar á <a href="https://timarit.is/">Tímarit.is</a> (Landsbókasafn Íslands – Háskólabókasafn). Blaðsíðutölin eru prentuð blaðsíðutöl Útvarpstíðinda.</p>
    <p>Síðurnar voru skrifaðar upp með gervigreind (Gemini) og skráðar með Claude, sem bar uppskriftina saman við skannaðar síður. Þetta er efni sem félagið skrifaði sjálft á sínum tíma og er því góð heimild um upphaf ÍRA, en hér er aðeins skrá yfir það og samantektir; textinn sjálfur er á Tímarit.is.</p>` : ''}
    <h2>Hvernig skráin var gerð</h2>
    <p>Texti blaðanna var lesinn úr PDF-skjölunum og greinarnar skráðar og dregnar saman með aðstoð gervigreindar (Claude). Nöfn eru skráð í nefnifalli. Það geta verið villur í skránni, t.d. rangt kallmerki eða nafn, og samantektir koma ekki í stað greinanna sjálfra.</p>
    <h2>Leitin</h2>
    <p>Leitin finnur orð sem <em>byrja</em> á leitarorðinu, svo „loftnet“ finnur líka „loftnetið“ og „loftnetum“. Það skiptir ekki máli hvort þú notar kommur eða séríslenska stafi: „jon“ finnur „Jón“ og „thor“ finnur „Þór“. Settu orð í gæsalappir til að leita að heilum orðasamböndum, t.d. "CQ WW". Veldu reit til að leita aðeins í höfundum, kallmerkjum o.s.frv., og síaðu eftir árum og tegund efnis.</p>
    <p>Skráin var síðast uppfærð ${esc(D.generated.slice(0, 10))}.</p>
  </div>`;
}

/* ─── start ─── */
fetch('data/cqtf.json').then(r => r.json()).then(d => {
  D = d;
  D.issues.forEach(i => { ISS[i.id] = i; });
  buildIndex();
  window.addEventListener('hashchange', () => {
    const { path } = parseHash();
    if (path.length || !document.getElementById('searchform')) { if (path.length) $main.innerHTML = ''; route(); }
    else route();
  });
  route();
}).catch(err => { $main.innerHTML = `<p class="empty">Gat ekki hlaðið efnisskránni (${esc(err.message)}).</p>`; });
