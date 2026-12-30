#!/usr/bin/env python3
"""Check pass over the flagged words (`"check": true` in `terms`), CHECK_BRIEF.md. Agreed with the user 2026-12-29.

Works on headwords (all issues together, grouped as in idord_sync.py), in three steps:
  1  the word also has an entry that is not flagged: compare the meanings (Sonnet)
  2  the rest, licence/exam words, and what step 1 left open: every use in CQ TF + the idord collections (Opus)
  3  what step 2 left open: web research (Opus with WebSearch/WebFetch)
The model only writes result files, data/termcheck/<job>.json. This script checks them (every quote against its page)
and collects the verdicts in data/term_check.json. The article files are never changed; idord_sync.py applies the
verdicts to the exported word list. All verdicts are AI work, not confirmed by ÍRA.

nightly.py runs this after the vocabulary backfill, only when nightly.json has "term_check": true
("term_check_steps": [1, 2] limits the steps). By hand:

    scripts/termcheck.py status            what is left
    scripts/termcheck.py find <word>       uses in CQ TF and entries in idord (the model runs this itself)
    scripts/termcheck.py check <file>      check a result file (the model runs this itself)
    scripts/termcheck.py merge             collect finished result files
"""
import functools, hashlib, json, re, sqlite3, sys
from collections import defaultdict
from datetime import date
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "scripts"))
import vocab
from idord_sync import IDORD, VERDICTS as STORE, fold

OUT, PACKETS = R / "data/termcheck", R / "tmp/termcheck/packets"
TRIES = OUT / "tries.json"
OPUS, SONNET = "claude-opus-5-6", "claude-sonnet-5-6"
MODELS = {1: SONNET, 2: OPUS, 3: OPUS}
SIZE = {1: 40, 2: 25, 3: 10}      # words per call
MAX_TRIES = 3
VERDICTS = ("staðfest", "leiðrétt", "á ekki við", "óvíst")
KEYS = {"id", "verdict", "term", "en", "meaning", "basis", "note"}
LICENCE = re.compile(r"leyfi|próf\b|prófs|nýliði", re.I)
ALLOWED = ["Read", "Glob", "Grep", f"Edit(/{OUT}/**)", f"Write(/{OUT}/**)",
           "Bash(python3 scripts/termcheck.py check:*)", "Bash(python3 scripts/termcheck.py find:*)"]
WEB = ["WebSearch", "WebFetch"]


def allowed(step):
    return ALLOWED + (WEB if step == 3 else [])


@functools.lru_cache(None)
def words():
    """{id: [entries of all issues, each with issue, page and the term fields]} for every headword."""
    out = defaultdict(list)
    for f in sorted((R / "data/articles").glob("*.json")):
        d = json.load(open(f))
        for t in d.get("terms") or []:
            out[fold(t["term"])].append(dict(t, issue=d["issue"]))
    return dict(out)


def flagged(entries):
    return sorted({f"{t['issue']} p{t['page']}" for t in entries if t["check"]})


def store():
    return json.load(open(STORE)) if STORE.exists() else {}


def next_step(i, entries, done):
    """The step a flagged word needs now, or None when it is settled (or all steps are used up)."""
    r = done.get(i)
    if r and set(flagged(entries)) <= set(r["flagged"]):
        if r["verdict"] != "óvíst" or r["step"] >= 3:
            return None
        return r["step"] + 1
    if any(not t["check"] and t["meaning"].strip() for t in entries) and not LICENCE.search(entries[0]["term"]):
        return 1
    return 2


def job(step, ids, model=None, tag=""):
    h = hashlib.sha1("|".join([str(step), *ids]).encode()).hexdigest()[:8]
    name = f"s{step}-{h}{tag}"
    return {"step": step, "ids": ids, "model": model or MODELS[step], "name": name, "file": OUT / f"{name}.json"}


def batches(steps=(1, 2, 3)):
    """Work for the nightly run: ([jobs], names of skipped jobs)."""
    OUT.mkdir(exist_ok=True)
    done, todo = store(), defaultdict(list)
    for i, e in words().items():
        if flagged(e):
            todo[next_step(i, e, done)].append(i)
    t, out, skipped = tries(), [], []
    for s in steps:
        # licence words together and first, so that they can share sources
        ids = sorted(todo[s], key=lambda i: (not LICENCE.search(words()[i][0]["term"]), i))
        for n in range(0, len(ids), SIZE[s]):
            j = job(s, ids[n:n + SIZE[s]])
            (skipped if t.get(j["name"], 0) >= MAX_TRIES else out).append(j)
    return out, [j["name"] for j in skipped]


def tries():
    return json.load(open(TRIES)) if TRIES.exists() else {}


def failed(j):
    t = tries()
    t[j["name"]] = t.get(j["name"], 0) + 1
    TRIES.write_text(json.dumps(t, indent=1))


# ---------- evidence ----------
@functools.lru_cache(None)
def corpus():
    """[(issue, page, text on one line)] of every issue, oldest first."""
    out = []
    for f in sorted((R / "text").glob("*.txt")):
        for p, (_, _, s) in vocab.pages_of(f.stem).items():
            out.append((f.stem, p, re.sub(r"\s+", " ", re.sub(r"(\w)[-\xad]\s*\n\s*(\w)", r"\1\2", s))))
    return out


def pattern(term):
    """Finds the word and its inflections: the end of a longer word may change. Short words and capitals: exact."""
    parts = []
    for w in re.findall(r"\w+|[^\w\s]", term):
        if len(w) >= 5 and not w.isupper() and w.isalpha():
            parts.append(re.escape(w[:max(4, len(w) - 2)]) + r"\w*")
        else:
            parts.append(re.escape(w) + (r"\w{0,3}" if len(w) == 4 and w.isalpha() and not w.isupper() else ""))
    exact = term.isupper() or len(term) <= 3
    return re.compile(r"(?<!\w)" + r"\s*".join(parts) + r"(?!\w)", 0 if exact else re.I)


def uses(terms, limit=6, width=140, skip=()):
    """(number of pages with the word, [snippets spread over the years])."""
    hits, seen = [], set(skip)
    pats = [pattern(t) for t in dict.fromkeys(terms) if t.strip()]
    for iid, p, s in corpus():
        m = next((m for m in (x.search(s) for x in pats) if m), None)
        if m:
            hits.append((iid, p, "…" + s[max(0, m.start() - width):m.end() + width].strip() + "…"))
    fresh = [h for h in hits if f"{h[0]} p{h[1]}" not in seen]
    if len(fresh) > limit:
        fresh = [fresh[round(k * (len(fresh) - 1) / (limit - 1))] for k in range(limit)]
    return len(hits), [{"where": f"{i} p{p}", "text": x} for i, p, x in fresh]


def idord(terms, en=(), limit=5):
    db = IDORD / "idord.db"
    if not db.exists():
        return []
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    q = """SELECT DISTINCT c.id, s.code FROM terms t JOIN concepts c ON c.id=t.concept_id JOIN sources s ON s.id=c.source_id
           WHERE t.lang=? AND t.term_norm=? AND s.code!='CQTF' ORDER BY s.code!='RAFT', s.priority DESC LIMIT ?"""
    out, seen = [], set()
    for lang, group in (("is", terms), ("en", en)):
        for w in group:
            for cid, code in con.execute(q, (lang, " ".join(w.lower().split()), limit)):
                if cid in seen or len(out) >= limit:
                    continue
                seen.add(cid)
                get = lambda l: [r[0] for r in con.execute("SELECT term FROM terms WHERE concept_id=? AND lang=?", (cid, l))]
                d = con.execute("SELECT text FROM definitions WHERE concept_id=? AND lang='is'", (cid,)).fetchone()
                out.append({"code": code, "is": get("is"), "en": get("en"), "definition": d[0][:300] if d else ""})
    con.close()
    return out


def packet(j):
    PACKETS.mkdir(parents=True, exist_ok=True)
    done, out = store(), []
    for i in j["ids"]:
        e = words()[i]
        fl, ok = [t for t in e if t["check"]], [t for t in e if not t["check"]]
        entries = fl[:6] + (ok if len(ok) <= 5 else [ok[round(k * (len(ok) - 1) / 4)] for k in range(5)])
        names = list(dict.fromkeys(t["term"] for t in e))
        en = list(dict.fromkeys(x for t in e for x in t["en"]))
        n, u = (0, []) if j["step"] == 1 else uses(names, skip={f"{t['issue']} p{t['page']}" for t in entries})
        row = {"id": i, "term": (fl or e)[0]["term"], "kind": (fl or e)[0]["kind"],
               "variants": list(dict.fromkeys(names[1:] + [v for t in e for v in t["variants"]]))[:8], "en": en[:6],
               "entries": [{"where": f"{t['issue']} p{t['page']}", "flagged": t["check"], "meaning": t["meaning"],
                            "quote": t["quote"]} for t in entries]}
        if j["step"] > 1:
            row.update(pages_with_word=n, uses=u, idord=idord(names, en))
        if j["step"] > 1 and i in done:
            row["earlier_check"] = {k: done[i][k] for k in ("verdict", "meaning", "note")}
        out.append(row)
    f = PACKETS / f"{j['name']}.json"
    f.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return f


def prompt(j):
    f = packet(j)
    what = {1: "Each word also has entries that are NOT flagged. Compare: does the flagged entry have the same sense, is it "
               "a second sense, or is it wrong? A cqtf basis may be the quote of one of the entries.",
            2: "Settle the words from CQ TF itself and the idord entries. Web research is not available; what needs it is `óvíst`.",
            3: "Web research is allowed for these words (see that section). Earlier checks from CQ TF alone did not settle them."}
    return (f"Read {R}/CHECK_BRIEF.md carefully and follow it exactly (project root {R}).\n"
            f"Packet: `{f.relative_to(R)}` ({len(j['ids'])} words). Write the results to `{j['file'].relative_to(R)}`.\n"
            f"{what[j['step']]}\nReport briefly: how many words per verdict, and any problems.")


# ---------- results ----------
def check(path, ids=None):
    """(errors, warnings) for one result file."""
    try:
        d = json.load(open(path))
        rows = d["results"]
        assert set(d) == {"results"} and isinstance(rows, list)
    except Exception as e:
        return [f'must be exactly {{"results": [...]}}: {e!r}'], []
    if ids is None:
        f = PACKETS / Path(path).name
        ids = [w["id"] for w in json.load(open(f))] if f.exists() else None
    errs, warns, seen = [], [], []
    web_ok = Path(path).name.startswith("s3-")
    for r in rows:
        if not isinstance(r, dict) or set(r) != KEYS:
            errs.append(f"{r.get('id') if isinstance(r, dict) else r!r}: fields must be exactly {sorted(KEYS)}"); continue
        n = r["id"]; seen.append(n)
        if r["verdict"] not in VERDICTS:
            errs.append(f"{n}: verdict must be one of {VERDICTS}")
        if not all(isinstance(r[k], str) for k in ("term", "meaning", "note")) or not (
                isinstance(r["en"], list) and all(isinstance(x, str) for x in r["en"])) or not isinstance(r["basis"], list):
            errs.append(f"{n}: wrong type in term, meaning, note, en or basis"); continue
        if len(r["meaning"]) > 300:
            errs.append(f"{n}: meaning is too long ({len(r['meaning'])} characters)")
        settled = r["verdict"] in ("staðfest", "leiðrétt")
        if settled and not (r["meaning"].strip() and r["basis"]):
            errs.append(f"{n}: {r['verdict']} needs a meaning and at least one basis")
        if r["verdict"] in ("á ekki við", "óvíst") and not r["note"].strip():
            errs.append(f"{n}: {r['verdict']} needs a note")
        for b in r["basis"]:
            if not isinstance(b, dict) or set(b) != {"type", "ref", "quote"} or not all(isinstance(x, str) for x in b.values()):
                errs.append(f"{n}: a basis must have exactly type, ref and quote (texts)"); continue
            if b["type"] == "cqtf":
                w = quote_problem(b)
                if w:
                    (errs if w.startswith("!") else warns).append(f"{n}: {w.lstrip('!')}")
            elif b["type"] == "idord":
                code, _, term = b["ref"].partition(": ")
                if not any(code == x["code"] and term.lower() in (y.lower() for y in x["is"]) for x in idord([term], limit=99)):
                    errs.append(f"{n}: idord basis {b['ref']!r} not found (write it as \"CODE: íslenskt orð\")")
            elif b["type"] == "web" and web_ok:
                if not re.match(r"https?://[^/]+\.[^/]+/", b["ref"] + "/") or not b["quote"].strip():
                    errs.append(f"{n}: a web basis needs the full address and a quote")
            else:
                errs.append(f"{n}: basis type {b['type']!r} is not allowed here")
    if ids is not None:
        for x in ids:
            if seen.count(x) != 1:
                errs.append(f"{x}: must be in the results exactly once (found {seen.count(x)})")
        errs += [f"{x}: is not in the packet" for x in seen if x not in ids]
    return errs, warns


def quote_problem(b):
    m = re.fullmatch(r"(\S+) p(\d+)", b["ref"])
    if m and not (R / "text" / f"{m[1]}.txt").exists():      # Útvarpstíðindi 1946–47: compare with the collected quotes
        have = [vocab.norm(t["quote"]) for e in words().values() for t in e if f"{t['issue']} p{t['page']}" == b["ref"]]
        if have:
            q = vocab.norm(b["quote"])
            return None if q and any(q in h for h in have) else f"quote not found in {b['ref']}: {b['quote'][:60]!r}"
    if not m or not (R / "text" / f"{m[1]}.txt").exists():
        return f"!cqtf basis {b['ref']!r} must be \"<issue> p<PDF page>\""
    pg = {p: vocab.norm(t[2]) for p, t in vocab.pages_of(m[1]).items()}
    text, q = pg.get(int(m[2]), ""), vocab.norm(b["quote"])
    if not q:
        return f"!cqtf basis {b['ref']} has no quote"
    if len(text) < 100 or q in text + pg.get(int(m[2]) + 1, ""):
        return None
    blocks = vocab.SequenceMatcher(None, text, q, autojunk=False).get_matching_blocks()
    if sum(x.size for x in blocks if x.size >= 4) >= 0.8 * len(q):
        return None
    other = [p for p, s in pg.items() if len(q) >= 12 and q in s]
    return f"quote not found in {b['ref']}: {b['quote'][:60]!r}" + (f", but it is on p{other[0]}" if other else "")


def ready(j):
    return j["file"].exists() and not check(j["file"], j["ids"])[0]


def settle(r):
    """A flag is only cleared on evidence that can be found: without it the verdict falls back to `óvíst`."""
    if r["verdict"] in ("staðfest", "leiðrétt") and all(b["type"] == "cqtf" and quote_problem(b) for b in r["basis"]):
        r["note"] = (r["note"] + f" [Var {r['verdict']}, en tilvitnunin fannst ekki.]").strip()
        r["verdict"] = "óvíst"


def merge(j):
    """Put the verdicts of one finished job into data/term_check.json. Returns a log line."""
    done, count = store(), defaultdict(int)
    odd = {w.split(": ")[0] for w in check(j["file"], j["ids"])[1]}
    for r in json.load(open(j["file"]))["results"]:
        settle(r)
        done[r["id"]] = dict(r, step=j["step"], model=j["model"], date=f"{date.today()}", flagged=flagged(words()[r["id"]]))
        count[r["verdict"]] += 1
    tmp = STORE.with_name(STORE.name + ".tmp")
    tmp.write_text(json.dumps(dict(sorted(done.items())), ensure_ascii=False, indent=1) + "\n")
    tmp.replace(STORE)
    return f"{j['name']}: " + ", ".join(f"{v} {k}" for k, v in count.items()) + (f"; {len(odd)} words with a quote not found" if odd else "")


if __name__ == "__main__":
    cmd, args = (sys.argv[1] if len(sys.argv) > 1 else "status"), sys.argv[2:]
    if cmd == "check" and args:
        bad = 0
        for f in args:
            errs, warns = check(f)
            bad += bool(errs)
            print("\n".join([f"warning: {w}" for w in warns] + [f"ERROR: {e}" for e in errs] + ([] if errs else [f"{f}: OK"])))
        sys.exit(1 if bad else 0)
    elif cmd == "find" and args:
        w = " ".join(args)
        n, u = uses([w], limit=12)
        pre = fold(w)[:max(4, len(fold(w)) - 2)]
        near = [{"term": e[0]["term"], "meaning": next((t["meaning"] for t in e if t["meaning"] and not t["check"]), "")}
                for i, e in words().items() if i.startswith(pre)][:12]
        print(json.dumps({"pages_with_word": n, "uses": u, "cqtf_words": near, "idord": idord([w], [w], 8)}, ensure_ascii=False, indent=1))
    elif cmd == "merge":
        print("\n".join(merge(j) for j in batches()[0] if ready(j)) or "nothing to merge")
    elif cmd == "status":
        b, sk = batches()
        v = defaultdict(int)
        for r in store().values():
            v[r["verdict"]] += 1
        for s in (1, 2, 3):
            x = [j for j in b if j["step"] == s]
            print(f"step {s} ({MODELS[s]}): {len(x)} calls, {sum(len(j['ids']) for j in x)} words")
        print(f"verdicts so far: {dict(v) or 'none'}; skipped after {MAX_TRIES} tries: {sk or 'none'}")
    else:
        sys.exit(__doc__)
