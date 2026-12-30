# CQ TF index

A searchable index (in Icelandic) of all 176 issues of CQ TF, the ÍRA newsletter, 1964–2026.
Static site in `site/`, meant to go on tf5nn.github.io later. The PDFs stay on ira.is; the site only links to them.

## How it works

1. `scripts/extract_text.py`: text from `pdf/` → `text/<id>.txt` (per page) + `data/issues.json` (metadata, ira.is URLs).
   Issue id = `year-<series><volume>-<issue>`, e.g. `1975-d11-02` (d = CQ TF de IRA, c = CQ TF), because
   year+issue is not unique (1975, 1979, 1983 each have two "1. tbl.").
2. Indexing: Claude reads each issue following `AGENT_BRIEF.md` and writes `data/articles/<id>.json`
   (big issues are split into `<id>.partN.json` by page range). `scripts/validate.py` checks every file.
   The work is split into 126 units in `data/queue.json`.
3. `scripts/build.py`: merges everything into `site/data/cqtf.json` (articles, issues, person registry)
   and writes `data/qa-report.md` (things to review: callsigns with several names, low-confidence items, …).

## The nightly run

`systemctl --user` timer **cqtf-index.timer**: every night at 00:00, only on AC power, runs
`scripts/nightly.py`. That takes units one at a time with headless Claude Code (Opus) until the 5-hour usage
limit is hit (or 4¾ hours have passed, or two units fail in a row), then rebuilds the site data. Log:
`logs/nightly-YYYY-MM-DD.log`.

    systemctl --user list-timers cqtf-index.timer     # next run
    systemctl --user disable --now cqtf-index.timer   # stop the nightly runs
    systemctl --user enable --now cqtf-index.timer    # start them again
    python3 scripts/progress.py                       # how far along
    python3 scripts/nightly.py --max-units 1          # run one unit by hand

## Viewing the site locally

    cd site && python3 -m http.server 8765    # then open http://127.0.0.1:8765

## Other folders

- `pageimg/`: pages with no text layer, rendered for the indexer to look at.
- `site/covers/`: cover thumbnails (240 px). `site/fonts/`: DM Sans + IBM Plex Mono from tf5nn.github.io.
- `data/pilot-v1/`: pilot output made with an earlier brief (these issues get redone).
- `data/manifest-archiver.json`: the CQ TF manifest from the web archiver (CT 112).

## Officials (embætti)

Every article file also has an `officials` list: club officers named in the masthead, annual meeting
reports or other articles (role, year, source, page). `scripts/build.py` merges these into terms
(e.g. "Gjaldkeri 1994–1999") and writes `data/officials.json` (by year and by person) plus the
`off`/`boards` keys in `site/data/cqtf.json`. The site shows them as a banner on person pages, as person
cards above search results, and on the page **Stjórnir** (`#/stjorn`). Files indexed before this was added
are backfilled automatically at the start of the nightly run (8 files per call). Same-year clashes for
formaður/varaformaður/ritari/gjaldkeri are listed in `data/qa-report.md`.

## Nightly budget (`nightly.json`)

`max_cost_usd`: work per night, in API-equivalent dollars as reported by Claude Code (a unit costs ~$1–3;
night 2 used ~$18 in 39 min). No new unit starts once tonight's total plus an average unit would pass it.
`max_hours`: time cap. `skip_dates`: ["2026-12-15"] skips the run that starts that day at 00:00.
Read at the start of each run, so edits apply from the next night.

## Points for review (`VAFAATRIDI.md`)

`VAFAATRIDI.md` (in Icelandic) lists everything from the indexing that needs a human with knowledge of the
club: unreadable pages, contradictions, guesses about authors and callsigns, corrections that were made,
and cross-issue findings (one name with several callsigns, two holders of an office in one year). Every
point has a permanent ID (`V-001`, …) that never changes or gets reused.

- Sources: the `review` list in each `data/articles/*.json` (the agent fills it, see AGENT_BRIEF.md),
  articles with `confidence: "low"`, and cross-checks over all issues.
- `scripts/review.py` rebuilds the file; `nightly.py` runs it after every build.
- The registry `data/review.json` maps points to IDs. To record an answer, set an item's `status` to
  `leyst` or `hafnað` and write the answer in `svar`, then run `scripts/review.py`. A point that disappears
  from the data (e.g. fixed in the article file) is kept and shown as gone.
- Full agent reports from each night: `logs/reports-YYYY-MM-DD.md`.
- Answers are kept as received in `data/svor/<date>.txt`, and each registry item records where its answer
  came from (`svar_frá`). The first round (2026-12-14, 126 answers) came from AI research the user ran, NOT
  from ÍRA; it is unconfirmed by the club. It was recorded in the registry and applied to the article files
  by `scripts/apply_svor_2026_12_14.py` (notes say "Samkvæmt AI-rannsókn … (óstaðfest af ÍRA)").
- Answers from Jónas Bjarnason, TF3JB (formaður ÍRA), 2026-12-14: `data/svor/2026-12-14-TF3JB.txt`; the
  edits are marked "Staðfest af TF3JB" in the article notes.
- His second round, 2026-12-30: `data/svor/2026-12-30-TF3JB.txt`, all 81 points then open (68 resolved, 13 left open),
  applied by `scripts/apply_svor_2026_12_30.py`; notes say "Staðfest af TF3JB 30.12.2026".
- The questions page has a "Sýna afgreidd" toggle that shows resolved points with the question, the answer
  and its source, plus a comment box so the club can confirm or correct the answer.

## People with several callsigns (`data/aliases.json`)

One person known under several callsigns (licence class N/T, another call area, a foreign call) is listed
once in `data/aliases.json`; `build.py` merges them into one person keyed by the first callsign (if it is in
the data, else the most used one). The other callsigns go in the person's `cc` field, which the site
doesn't show yet, so in article callsign lists they are plain text, not links. An entry can be limited to
years (`{"call": "TF3SG", "to": 2005}`) when a callsign was later reissued. Source of the current list:
the AI research of 2026-12-14 (unconfirmed).
- The questions page for the club: `scripts/review_page.py` writes `review-page/index.html` from the registry.
  It is published as a claude.ai artifact (slug 3576bdcb-cf70-4386-9b65-f4f394e52e20). Readers type answers
  that stay in their own browser, then copy them all with "Afrita svör" and email them to TF5NN.
  The IDs stay the same, so saved answers still match after an update.

## Útvarpstíðindi 1946–1947 (`sources/utvarpstidindi/`)

Before CQ TF existed, the club had its own column in the magazine *Útvarpstíðindi* (September 1946 – May 1947).
Those 12 issues are in the index as a trusted source (the club's own texts), always marked with where they came
from. Full provenance: `sources/utvarpstidindi/HEIMILD.md`.

- Source: Tímarit.is page scans, found and transcribed by Gemini for TF5NN (2026-12-19); the folder is kept
  unchanged. Claude checked the transcription against the scans and wrote the entries
  (`scripts/utvarpstidindi_entries.py`, one-off). Not for publishing: only the index (summaries, names, links) goes out.
- `data/issues.json`: `"series": "Útvarpstíðindi"`, `"source": "utvarpstidindi"`, ids `1946-u9-15` … `1947-u10-09`,
  `page_range` = printed page numbers (validate.py and build.py use it instead of PDF pages), `timarit_first` =
  first page and its Tímarit.is page id (ids run on within a volume, so every page can be linked).
- The site labels them "Útvarpstíðindi · Tímarit.is", links to Tímarit.is, keeps them out of the CQ TF counts and
  covers, and the Stjórnir page says "Heimild: Útvarpstíðindi" for 1946–1947 (the first board, elected 21 Nov 1946).
- People named without a callsign there are not linked to anyone by name alone (`"names"` in `data/aliases.json`
  lists the known matches: Einar Pálsson TF3EA, Þorsteinn Gíslason TF6GI, Friðbjörn Aðalsteinsson).
- Words go to idord with `"pub": "Útvarpstíðindi"` and Tímarit.is links.
- `scripts/publish.py` will not send the index while cqtf.json holds these entries and the site code that labels
  them (app.js, style.css) is not on the public page (state `site_code` in `logs/published.json`).

## Shared pages (`scripts/publish.py`)

After every nightly run, `nightly.py` writes the questions page and runs `scripts/publish.py`, which updates
the two shared claude.ai pages (the user asked for this on 2026-12-14):

- the index, "CQ TF · Efnisyfirlit 1964–2026" (public, slug f1d0a967-c9c7-404d-9a61-a58f49b1f6d0): only
  `site/data/cqtf.json` is sent; the site code is never sent.
- the questions page, "Vafaatriði í efnisyfirliti CQ TF" (slug 3576bdcb-cf70-4386-9b65-f4f394e52e20):
  `review-page/index.html`.

A page is sent only if its content changed since the last publish (`logs/published.json`). It runs
headless Claude Code (Sonnet, about $0.15) with only the artifact tools. `CLAUDE_CODE_ARTIFACT=1` turns
those on in `-p` mode, and `--permission-mode auto` lets Claude Code's safety check approve the publish to
the public page (allow rules can't). Results go to the night's log as `publish:` lines. Manual run:
`python3 scripts/publish.py` (`--dry-run` to see what would be sent, `--force` to send anyway).

## Vocabulary backfill (from 2026-12-25)

The 123 issues indexed before 2026-12-17 had no word lists. When `data/queue.json` is done, the nightly run spends its
budget on them, oldest first: Opus up to 1989, Sonnet from 1990. The model gets only `VOCAB_BRIEF.md` and the issue
text, and may only write word files in `data/vocab/`. `scripts/vocab.py` checks them (format, and every quote against
the page text) and adds them to the article file as `terms`; a quote that is not found gets `"check": true`.
A job that fails three times is skipped and named in the log (`data/vocab/tries.json`).

    python3 scripts/vocab.py status     # what is left

## Check pass over the flagged words (built 2026-12-29)

Words collected with `"check": true` are settled with evidence by `scripts/termcheck.py` (the model's instructions:
`CHECK_BRIEF.md`). Step 1 compares a flagged entry with unflagged entries of the same word (Sonnet), step 2 uses every
use in CQ TF and the idord collections (Opus), step 3 is web research (Opus). The model only writes result files in
`data/termcheck/`; the script checks every quote and collects the verdicts in `data/term_check.json`. A verdict whose
quotes cannot be found falls back to `óvíst`. Article files are never changed; `idord_sync.py` applies the verdicts to
the exported word list (delete `data/term_check.json` to undo everything). Verdicts are AI work, not confirmed by ÍRA.

It is OFF until `nightly.json` has `"term_check": true`; `"term_check_steps": [1, 2]` limits the steps.

    python3 scripts/termcheck.py status     # what is left

The pass finished 2026-12-30 (1,284 words). `python3 scripts/word_lists.py` writes two lists from it: `word-review/index.html`
(the 120 unknown words as a page the club can answer, fixed numbers O-001 …) and `ORD-SEM-EIGA-EKKI-VID.md` (the 89 words
judged not to belong). Neither is published automatically.
