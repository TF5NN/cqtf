#!/usr/bin/env python3
"""Nightly CQ TF indexing run (started by the systemd user timer cqtf-index.timer).

First adds the officials list to older article files that lack it (backfill, a few files per call), then
works through data/queue.json one unit at a time with headless Claude Code (`claude -p`, Opus),
until one of these happens:
  - the 5-hour usage limit (or the weekly limit) is reached → stop for tonight
  - tonight's work budget (nightly.json: max_cost_usd, API-equivalent $) would be passed by the next unit
  - the time budget for tonight is used up (no new unit starts after START + max_hours)
  - two units in a row fail for another reason → stop, so nothing burns usage in a loop
  - every unit is done
Then it rebuilds site/data/cqtf.json, the QA report and VAFAATRIDI.md, and updates the two shared claude.ai
pages (the index and the questions page) through scripts/publish.py, but only when they changed, and saves the
vocabulary (`terms`) to the idord repository (scripts/idord_sync.py: commit + push, only when it changed).
When the queue is done, the rest of the budget goes to the vocabulary backfill (the user's go-ahead 2026-12-25): word
lists for the older files without `terms`, Opus up to 1989 and Sonnet from 1990 (scripts/vocab.py, VOCAB_BRIEF.md).
After that comes the check pass over the flagged words (scripts/termcheck.py, CHECK_BRIEF.md), only when nightly.json has
"term_check": true ("term_check_steps": which of the steps 1–3 to run; default all).
Everything goes to logs/nightly-YYYY-MM-DD.log.

Options:  --max-units N   (for testing)    --dry-run   (print what would run)
"""
import json, re, subprocess, sys, time
from datetime import datetime, timedelta
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "scripts"))
import termcheck, vocab

CLAUDE = "/home/tf5nn/.local/state/omarchy/agent-accounts/bin/claude"
MODEL = "claude-opus-5-6"
MAX_HOURS = 4.75          # stop starting new units after this; the running one may finish
UNIT_TIMEOUT = 75 * 60    # seconds; a unit normally takes 3–10 minutes
LIMIT_RE = re.compile(r"usage limit|rate.?limit|limit reached|hit your .*limit|out of (extra )?usage|"
                      r"resets? (at|in)|oauth_org_not_allowed|429|403|overloaded", re.I)
ALLOWED = ["Read", "Write", "Edit", "Glob", "Grep",
           "Bash(python3 scripts/validate.py:*)", "Bash(pdftoppm:*)"]
# The vocabulary calls may only write word files; everything else is refused (dontAsk).
VOCAB_ALLOWED = ["Read", "Glob", "Grep", f"Edit(/{R}/data/vocab/**)", f"Write(/{R}/data/vocab/**)",
                 "Bash(python3 scripts/vocab.py check:*)", "Bash(python3 scripts/vocab.py page:*)"]

start = datetime.now()
log_path = R / "logs" / f"nightly-{start:%Y-%m-%d}.log"
log_path.parent.mkdir(exist_ok=True)


def log(msg):
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {msg}"
    print(line, flush=True)
    with open(log_path, "a") as f:
        f.write(line + "\n")


def fname(it):
    return f"{it['id']}.part{it['part']}.json" if it["pages"] else f"{it['id']}.json"


def missing(u):
    return [it for it in u["issues"] if not (R / "data/articles" / fname(it)).exists()]


BACKFILL_BATCH = 8         # files per officials-backfill call


def articles_state():
    return {f.name: f.read_bytes() for f in (R / "data/articles").glob("*.json")}


def needs_officials():
    """Existing article files written before the officials list was added to the brief."""
    out = []
    for f in sorted((R / "data/articles").glob("*.json")):
        try:
            if "officials" not in json.load(open(f)):
                out.append(f.name)
        except Exception:
            pass
    return out


def backfill_prompt(files):
    lines = "\n".join(f"- data/articles/{f}" for f in files)
    return f"""Read /home/tf5nn/Work/cqtf-index/AGENT_BRIEF.md (project root /home/tf5nn/Work/cqtf-index), especially the
section "Officials (`officials`)". These article files were written before that section existed:
{lines}
For each file, ADD the top-level "officials" list for the issue and page range of that file ("issue", "pages").
Change nothing else in the file. To find the sources without rereading everything: use the file's own article list
(masthead/editor info in issue_meta, félagsstarf/minning/saga/leiðari articles, notes that mention the board) and
Grep text/<issue id>.txt for words like formaður, formanns, gjaldker, ritari, ritstjór, stjórn, aðalfund,
QSL-stjór, QSL-stof, heiðursfélag, kosin, kjörin, endurskoð, prófnefnd; then read those pages in full
(`=== SÍÐA n ===` marks PDF page n), plus pages 1–3 (masthead). Run python3 scripts/validate.py on each file until
it prints OK. Report briefly: files done and how many officials each."""


def main():
    args = sys.argv[1:]
    max_units = int(args[args.index("--max-units") + 1]) if "--max-units" in args else 10**6
    dry = "--dry-run" in args
    queue = json.load(open(R / "data/queue.json"))
    todo = [u for u in queue if missing(u)]
    cfg = {"max_cost_usd": 10**6, "max_hours": MAX_HOURS, "skip_dates": []}
    if (R / "nightly.json").exists():
        cfg.update(json.load(open(R / "nightly.json")))
    if f"{start:%Y-%m-%d}" in cfg["skip_dates"] and not dry:
        log(f"=== {start:%Y-%m-%d} is in skip_dates (nightly.json), not running tonight"); return
    log(f"=== start: {len(todo)} of {len(queue)} units left, model {MODEL}, "
        f"budget ${cfg['max_cost_usd']} / {cfg['max_hours']} h")
    deadline = start + timedelta(hours=cfg["max_hours"])
    spent, costs = 0.0, []
    fails = done_units = 0
    bf = needs_officials()
    batches = [bf[i:i + BACKFILL_BATCH] for i in range(0, len(bf), BACKFILL_BATCH)]
    if batches:
        log(f"officials backfill: {len(bf)} files in {len(batches)} batches")
    vb, skipped = vocab.batches()
    if vb or skipped:
        log(f"vocabulary: {len(vocab.lacking())} files left, {len(vb)} calls"
            + (f"; SKIPPED after {vocab.MAX_TRIES} failed tries: {', '.join(skipped)}" if skipped else ""))
    ck = []
    if cfg.get("term_check"):
        ck, skipped = termcheck.batches(cfg.get("term_check_steps", [1, 2, 3]))
        log(f"check pass: {sum(len(j['ids']) for j in ck)} words left in {len(ck)} calls"
            + (f"; SKIPPED after {termcheck.MAX_TRIES} failed tries: {', '.join(skipped)}" if skipped else ""))
    work = ([("bf", b) for b in batches] + [("unit", u) for u in todo] + [("vocab", b) for b in vb]
            + [("check", j) for j in ck])
    for kind, u in work:
        if done_units >= max_units:
            log("max-units reached, stopping"); break
        avg = sum(costs) / len(costs) if costs else 1.5
        if spent + avg > cfg["max_cost_usd"]:
            log(f"tonight's budget reached (${spent:.2f} spent of ${cfg['max_cost_usd']}), stopping"); break
        if datetime.now() >= deadline:
            log("time budget for tonight used up, stopping"); break
        if kind == "bf":
            files = u
            prompt = backfill_prompt(files)
            log(f"officials backfill: {', '.join(f[:-5] for f in files)}")
            remaining = lambda: [f for f in files if f in needs_officials()]
            targets = [R / "data/articles" / f for f in files]
            need = files
        elif kind == "vocab":
            need = u["jobs"]
            prompt = vocab.prompt(need)
            log(f"vocabulary ({u['model']}): " + ", ".join(f"{j['base']} p{j['pages'][0]}-{j['pages'][1]}" for j in need))
            remaining = lambda: [j for j in need if not vocab.ready(j)]
            targets = None
        elif kind == "check":
            need = [u]
            prompt = termcheck.prompt(u)
            log(f"check pass step {u['step']} ({u['model']}): {len(u['ids'])} words, {u['name']}")
            remaining = lambda: [j for j in need if not termcheck.ready(j)]
            targets = None
        else:
            need = missing(u)
            prompt = subprocess.run([sys.executable, str(R / "scripts/unit_prompt.py"), str(u["unit"])],
                                    capture_output=True, text=True, check=True).stdout
            ids = ", ".join(it["id"] + (f" p{it['pages'][0]}-{it['pages'][1]}" if it["pages"] else "") for it in need)
            log(f"unit {u['unit']}: {ids}")
            remaining = (lambda u=u: missing(u))
            targets = None
        if dry:
            print(prompt); done_units += 1; continue
        model, allowed, mode = MODEL, ALLOWED, "acceptEdits"
        if kind == "vocab":
            model, allowed, mode = u["model"], VOCAB_ALLOWED, "dontAsk"
        elif kind == "check":
            model, allowed, mode = u["model"], termcheck.allowed(u["step"]), "dontAsk"
        if kind in ("vocab", "check"):
            before = articles_state()
        t0 = time.time()
        try:
            p = subprocess.run(
                ["systemd-inhibit", "--what=idle:sleep", "--who=cqtf-index", "--why=CQ TF indexing",
                 CLAUDE, "-p", prompt, "--model", model, "--output-format", "json",
                 "--permission-mode", mode, "--allowedTools", *allowed,
                 "--no-session-persistence"],
                cwd=R, capture_output=True, text=True, timeout=UNIT_TIMEOUT)
            out, err, rc = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as e:
            out, err, rc = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout", -1
        mins = (time.time() - t0) / 60
        result, cost, is_err = "", None, rc != 0
        try:
            j = json.loads(out)
            result = str(j.get("result", ""))
            is_err = is_err or bool(j.get("is_error"))
            cost = j.get("total_cost_usd")
            usage = j.get("usage", {})
        except Exception:
            result, usage = (out or "")[-2000:], {}
        still = remaining()
        ok_files = len(need) - len(still)
        if kind in ("vocab", "check") and articles_state() != before:
            log(f"  STOP: the {kind} call changed data/articles, nothing was merged; look at this by hand"); break
        vfiles = [] if kind in ("vocab", "check") else targets if targets else [R / "data/articles" / fname(it) for it in need if it not in still]
        val = subprocess.run([sys.executable, str(R / "scripts/validate.py")] + [str(f) for f in vfiles],
                             capture_output=True, text=True).stdout if vfiles and ok_files else ""
        bad = [l for l in val.splitlines() if "ERROR" in l]
        tok = f"in={usage.get('input_tokens')} cache_read={usage.get('cache_read_input_tokens')} out={usage.get('output_tokens')}" if usage else ""
        log(f"  → {ok_files}/{len(need)} files written, {len(bad)} validation errors, {mins:.1f} min, rc={rc} {tok}"
            + (f" (API-equivalent ${cost:.2f})" if cost else ""))
        report = re.sub(r"\s+", " ", result).strip()
        if report:
            log(f"  report: {report[:1500]}")
            with open(R / f"logs/reports-{start:%Y-%m-%d}.md", "a") as rf:   # full, untruncated reports
                rf.write(f"## {datetime.now():%Y-%m-%d %H:%M} · {kind} {u['unit'] if kind == 'unit' else ''}\n\n{result.strip()}\n\n")
        if err.strip() and (is_err or not ok_files):
            log(f"  stderr: {re.sub(r'\s+', ' ', err)[-600:]}")
        if kind == "vocab":
            for line in vocab.merge_ready():
                log(f"  {line}")
        if kind == "check" and not still:
            log(f"  {termcheck.merge(u)}")
        done_units += 1
        if cost:
            spent += cost; costs.append(cost)
        if still:
            if LIMIT_RE.search(result + " " + err):
                log("usage limit reached (or API refused), stopping for tonight"); break
            if kind == "vocab":
                vocab.failed(still)
            if kind == "check":
                termcheck.failed(u)
            fails += 1
            if fails >= 2:
                log("two units in a row did not finish, stopping to be safe"); break
        else:
            fails = 0
    b = subprocess.run([sys.executable, str(R / "scripts/build.py")], capture_output=True, text=True)
    log(f"build: {b.stdout.strip() or b.stderr.strip()[-300:]}")
    v = subprocess.run([sys.executable, str(R / "scripts/review.py")], capture_output=True, text=True)
    log(f"review: {v.stdout.strip() or v.stderr.strip()[-300:]}")
    if dry:
        pass
    elif b.returncode or v.returncode:
        log("build or review failed, the shared pages were not updated")
    else:   # update the two shared claude.ai pages (the user asked for this on 2026-12-14)
        q = subprocess.run([sys.executable, str(R / "scripts/review_page.py")], capture_output=True, text=True)
        log(f"questions page: {q.stdout.strip() or q.stderr.strip()[-300:]}")
        try:
            p = subprocess.run([sys.executable, str(R / "scripts/publish.py")],
                               capture_output=True, text=True, timeout=25 * 60)
            for line in (p.stdout.strip() or p.stderr.strip()[-600:] or "nothing printed").splitlines():
                log(f"publish: {line}")
        except subprocess.TimeoutExpired:
            log("publish: timed out after 25 min")
    if not dry:   # save the vocabulary to the idord repo (the user asked on 2026-12-17)
        try:
            p = subprocess.run([sys.executable, str(R / "scripts/idord_sync.py")],
                               capture_output=True, text=True, timeout=5 * 60)
            for line in (p.stdout.strip() + "\n" + p.stderr.strip()[-600:]).strip().splitlines():
                log(f"idord: {line}")
        except subprocess.TimeoutExpired:
            log("idord: sync timed out after 5 min")
    left = sum(1 for u in json.load(open(R / "data/queue.json")) if missing(u))
    log(f"=== end: {left} units left, {len(vocab.lacking())} files without words, ${spent:.2f} API-equivalent tonight")


if __name__ == "__main__":
    main()
