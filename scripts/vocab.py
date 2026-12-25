#!/usr/bin/env python3
"""Vocabulary backfill: word lists (`terms`) for article files written before 2026-12-17 (VOCAB_BRIEF.md).

The model only writes word files, data/vocab/<article file>.p<first>-<last>.json. This script checks them and adds
them to data/articles/<article file>.json as `terms`; nothing else in the article file can change.
Issues up to 1989 go to Opus, later ones to Sonnet (the user's decision 2026-12-25 after a one-issue comparison).
Used by scripts/nightly.py. By hand:

    scripts/vocab.py status             what is left
    scripts/vocab.py check <word file>  check a word file (the model runs this itself)
    scripts/vocab.py page <issue id> <page>   render one PDF page to tmp/ (for scrambled text)
    scripts/vocab.py merge              add every finished word list to its article file
"""
import json, os, re, subprocess, sys, tempfile
from difflib import SequenceMatcher
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "scripts"))
import validate

ART, VOC = R / "data/articles", R / "data/vocab"
OPUS, SONNET, LAST_OPUS_YEAR = "claude-opus-5-6", "claude-sonnet-5-6", 1989
CHUNK = 45000        # characters of issue text per call: long issues are split, short ones share a call
MAX_FILES = 6        # word files per call
MAX_TRIES = 3        # a job that fails this often is skipped and reported
TRIES = VOC / "tries.json"
PAGE_RE = re.compile(r"^=== SÍÐA (\d+)")


def pages_of(iid):
    """{page: (first line, last line, text)} from text/<id>.txt (line numbers from 1)."""
    out, cur, first, buf = {}, None, 0, []
    lines = open(R / "text" / f"{iid}.txt").read().split("\n")
    for n, l in enumerate(lines + ["=== SÍÐA 0"], 1):
        m = PAGE_RE.match(l)
        if m:
            if cur:
                out[cur] = (first, n - 1, "\n".join(buf))
            cur, first, buf = int(m.group(1)), n, []
        else:
            buf.append(l)
    return out


def chunks(base, d):
    """Split the article file's page range into jobs of at most ~CHUNK characters."""
    lo, hi = d["pages"]
    pg = pages_of(d["issue"])
    size = lambda p: len(pg[p][2]) if p in pg else 0
    parts = max(1, -(-sum(size(p) for p in range(lo, hi + 1)) // CHUNK))
    target = sum(size(p) for p in range(lo, hi + 1)) / parts
    out, a, acc = [], lo, 0
    for p in range(lo, hi + 1):
        acc += size(p)
        if p == hi or (acc >= target and len(out) < parts - 1):
            have = [q for q in range(a, p + 1) if q in pg]
            out.append({"base": base, "issue": d["issue"], "pages": [a, p], "chars": acc,
                        "lines": [pg[have[0]][0], pg[have[-1]][1]] if have else None,
                        "file": VOC / f"{base}.p{a:03d}-{p:03d}.json"})
            a, acc = p + 1, 0
    return out


def lacking():
    """Article files without `terms`, oldest first: [(base, data)]."""
    out = []
    for f in sorted(ART.glob("*.json")):
        d = json.load(open(f))
        if "terms" not in d and (R / "text" / f"{d['issue']}.txt").exists():
            out.append((f.stem, d))
    return out


def norm(s):
    return re.sub(r"[\W_]+", "", s.replace("\xad", "")).lower()


def check(path):
    """(errors, warnings, term numbers whose quote was not found) for one word file."""
    path = Path(path)
    m = re.fullmatch(r"(.+)\.p(\d+)-(\d+)\.json", path.name)
    if not m or not (ART / f"{m.group(1)}.json").exists():
        return [f"file name {path.name} does not match a job"], [], []
    lo, hi = int(m.group(2)), int(m.group(3))
    try:
        w = json.load(open(path))
    except Exception as e:
        return [f"cannot be read: {e}"], [], []
    d = json.load(open(ART / f"{m.group(1)}.json"))
    if not isinstance(w, dict) or set(w) != {"issue", "terms"} or w["issue"] != d["issue"] or not isinstance(w["terms"], list):
        return [f'must be exactly {{"issue": "{d["issue"]}", "terms": [...]}}'], [], []
    errs = term_errors(m.group(1), dict(d, terms=w["terms"]))
    warns, odd = [], []
    pg = {p: norm(t[2]) for p, t in pages_of(d["issue"]).items()}
    for n, t in enumerate(w["terms"], 1):
        if not isinstance(t, dict) or not isinstance(t.get("page"), int) or not isinstance(t.get("quote"), str):
            continue   # already an error above
        p, q = t["page"], norm(t["quote"])
        if not lo <= p <= hi:
            errs.append(f"terms {n} ({t.get('term')!r}): page {p} is outside your pages {lo}-{hi}"); continue
        text = pg.get(p, "")
        if len(text) < 100:
            continue   # no text layer (scan, ad, cover): nothing to compare with
        if not q or q in text or q in text + pg.get(p + 1, ""):
            continue
        blocks = SequenceMatcher(None, text, q, autojunk=False).get_matching_blocks()
        if sum(b.size for b in blocks if b.size >= 4) >= 0.8 * len(q):
            continue   # same words apart from repaired text-layer errors
        odd.append(n)
        other = [x for x in range(lo, hi + 1) if len(q) >= 12 and q in pg.get(x, "")]
        warns.append(f"terms {n} ({t.get('term')!r}): quote not found on page {p}"
                     + (f", but it is on page {other[0]}" if other else ""))
    return errs, warns, odd


def term_errors(base, d):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / f"{base}.json"
        f.write_text(json.dumps(d, ensure_ascii=False))
        return [e for e in validate.check(f)[0] if e.startswith("terms")]


def ready(job):
    return job["file"].exists() and not check(job["file"])[0]


def merge(base, d):
    """Add the word lists of all jobs of one article file. Returns (terms, flagged quotes)."""
    terms, seen, flagged = [], {}, 0
    for job in chunks(base, d):
        odd = set(check(job["file"])[2])
        for n, t in enumerate(json.load(open(job["file"]))["terms"], 1):
            key = t["term"].strip().lower()
            if key in seen:      # found in two parts of a split issue: keep the first, collect the variants
                old = seen[key]
                old["variants"] += [v for v in t["variants"] if v not in old["variants"]]
                continue
            if n in odd:         # quote not in the text layer (often an ad or a diagram): a human may want to look
                flagged += 1
                t["check"] = True
            seen[key] = t
            terms.append(t)
    add_terms(base, terms)
    return len(terms), flagged


def add_terms(base, terms):
    """Insert `terms` at the end of the article file as text, so that every other byte stays as it was."""
    f = ART / f"{base}.json"
    old = f.read_text()
    body = old.rstrip()
    assert body.endswith("}") and "terms" not in json.loads(old)
    new = (body[:-1].rstrip() + ',\n  "terms": ['
           + ",".join("\n    " + json.dumps(t, ensure_ascii=False) for t in terms) + ("\n  " if terms else "") + "]\n}\n")
    d = json.loads(new)
    assert d.pop("terms") == terms and d == json.loads(old), "merge would change other data"
    errs = term_errors(base, json.loads(new))
    assert not errs, errs[:3]
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_text(new)
    os.replace(tmp, f)


def merge_ready():
    """Merge every article file whose jobs are all done. Returns log lines."""
    out = []
    for base, d in lacking():
        jobs = chunks(base, d)
        if all(ready(j) for j in jobs):
            n, odd = merge(base, d)
            out.append(f"{base}: {n} words added" + (f", {odd} quotes not found in the text (marked check)" if odd else ""))
    return out


def tries():
    return json.load(open(TRIES)) if TRIES.exists() else {}


def failed(jobs):
    t = tries()
    for j in jobs:
        t[j["file"].name] = t.get(j["file"].name, 0) + 1
    TRIES.write_text(json.dumps(t, indent=1))


def batches():
    """Work for the nightly run: ([{model, jobs}], names of skipped jobs)."""
    VOC.mkdir(exist_ok=True)
    t, out, skipped = tries(), [], []
    for base, d in lacking():
        model = OPUS if int(d["issue"][:4]) <= LAST_OPUS_YEAR else SONNET
        for j in chunks(base, d):
            if ready(j):
                continue
            if t.get(j["file"].name, 0) >= MAX_TRIES:
                skipped.append(j["file"].name); continue
            last = out[-1] if out else None
            if (last and last["model"] == model and len(last["jobs"]) < MAX_FILES
                    and sum(x["chars"] for x in last["jobs"]) + j["chars"] <= CHUNK):
                last["jobs"].append(j)
            else:
                out.append({"model": model, "jobs": [j]})
    return out, skipped


def render(iid, page):
    pdf = next(i["pdf_file"] for i in json.load(open(R / "data/issues.json")) if i["id"] == iid)
    out = R / "tmp" / f"{iid}-v{int(page)}"
    subprocess.run(["pdftoppm", "-r", "90", "-png", "-singlefile", "-f", str(int(page)), "-l", str(int(page)),
                    str(R / "pdf" / pdf), str(out)], check=True)
    return f"{out}.png"


def prompt(jobs):
    lines = []
    for j in jobs:
        a, b = j["pages"]
        imgs = [f"pageimg/{j['issue']}-p{p}.png" for p in range(a, b + 1) if (R / f"pageimg/{j['issue']}-p{p}.png").exists()]
        where = f"`text/{j['issue']}.txt` lines {j['lines'][0]}–{j['lines'][1]}" if j["lines"] else "no text layer"
        lines.append(f"- issue `{j['issue']}`, PDF pages {a}–{b}: {where} → write `{j['file'].relative_to(R)}`"
                     + (f"\n  page images: {', '.join(imgs)}" if imgs else ""))
    return (f"Read {R}/VOCAB_BRIEF.md carefully and follow it exactly (project root {R}).\nYour jobs:\n" + "\n".join(lines)
            + "\nFinish and check one word file before starting the next. "
              "Report briefly: number of words per file, how many with check true, and any problems.")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "check" and sys.argv[2:]:
        bad = 0
        for f in sys.argv[2:]:
            errs, warns, _ = check(f)
            bad += bool(errs)
            print("\n".join([f"warning: {w}" for w in warns] + [f"ERROR: {e}" for e in errs] + ([] if errs else [f"{f}: OK"])))
        sys.exit(1 if bad else 0)
    elif cmd == "page" and len(sys.argv) == 4:
        print(render(sys.argv[2], sys.argv[3]))
    elif cmd == "merge":
        print("\n".join(merge_ready()) or "nothing to merge")
    elif cmd == "status":
        b, sk = batches()
        for m in (OPUS, SONNET):
            x = [y for y in b if y["model"] == m]
            print(f"{m}: {len(x)} calls, {sum(len(y['jobs']) for y in x)} word files, {sum(j['chars'] for y in x for j in y['jobs'])} characters")
        print(f"{len(lacking())} article files without words; skipped after {MAX_TRIES} tries: {sk or 'none'}")
    else:
        sys.exit(__doc__)
