# Instructions for indexing CQ TF issues

You are building one part of a searchable index of **CQ TF**, the newsletter of
Íslenskir radíóamatörar (ÍRA), 1964–2026. Your job: read the text of an issue
and write a structured list of the articles in it. **Every value you write must be in
Icelandic** (titles, summaries, tags), even if the article is in English or Danish.

Project root: `/home/tf5nn/Work/cqtf-index`

## Inputs

- `data/issues.json`: issue metadata (`id`, `label`, `year`, `pdf_pages`, `empty_pages`, …).
- `text/<id>.txt`: the text of the issue. `=== SÍÐA n ===` marks the start of **PDF page n**.
  Read the whole range you were given, in chunks with the Read tool (offset/limit); do not skip anything.
- `pageimg/<id>-p<n>.png`: pages that had no text layer (scans, forms, schematics, photos,
  covers). Look at each one that falls in your range (Read tool shows images). Most are
  forms, covers or images; but if one holds article text, index it from the image.
- `pdf/<file>` (file name in `issues.json` → `pdf_file`): the PDF itself. Optional: if the text layer is too
  scrambled (mixed columns, tables) you may render a page to check it, e.g.
  `pdftoppm -r 80 -png -f 17 -l 17 pdf/<file> tmp/<issue id>-p17` and Read the PNG.

## Output

Write `data/articles/<id>.json` (or `data/articles/<id>.part<k>.json` if you were given a
page range, see "Page ranges" below). Then run:

    python3 scripts/validate.py data/articles/<file>.json

and fix everything it reports until it prints `OK`. Do not edit any other file.

Format:

```json
{
  "issue": "<issue id>",
  "pages": [1, 16],
  "issue_meta": {
    "date_text": "1. tbl. 2005, febrúar",
    "month": 2,
    "editors": [{"name": "Nafn Ritstjórason", "callsign": "TF3XX"}],
    "note": ""
  },
  "officials": [
    {"name": "Nafn Formannsson", "callsign": "TF3AA", "role": "formaður", "role_text": "formaður",
     "year": 2005, "year_end": null, "source": "haus", "page": 2}
  ],
  "review": [
    {"page": 5, "kind": "ólæsilegt", "text": "Kallbókarlistinn á bls. 5 er of óskýr til að lesa; listinn er ekki skráður."}
  ],
  "terms": [
    {"term": "standbylgja", "variants": [], "en": ["standing wave"], "kind": "tækniorð",
     "meaning": "...", "quote": "...", "page": 7, "check": false}
  ],
  "articles": [
    {
      "title": "Titill greinar",
      "title_inferred": false,
      "type": "tækni",
      "summary": "Stutt samantekt á íslensku ...",
      "authors": [{"name": "Nafn Höfundarson", "callsign": "TF3AB", "role": "höfundur"}],
      "mentioned": [{"name": "Nafn Nefndadóttir", "callsign": null}, {"name": null, "callsign": "OZ1ABC"}],
      "callsigns": ["TF3AB", "OZ1ABC"],
      "tags": ["loftnet", "80 m", "smíði"],
      "pdf_page_start": 5,
      "pdf_page_end": 6,
      "printed_page_start": 5,
      "confidence": "high",
      "notes": ""
    }
  ]
}
```
`issue_meta` only in the file (or part) that contains PDF page 1; elsewhere use `null`.
- `date_text`: the issue number/date as printed on the cover or masthead, in the form "2. tbl. 2022, apríl"
  (whatever parts are printed). `null` if nothing is printed. `month` 1–12: may be inferred from the content
  (e.g. "nú er maí"); if inferred, say so and why in `note`. Otherwise null.
- `note` (in Icelandic): the cover photo caption if it says something (who is in the photo, what event), and
  anything else worth knowing about the issue as a whole. Empty string otherwise.
- `editors`: the editor(s)/publisher (ritstjóri, ábyrgðarmaður) if stated, otherwise `[]`.

## Officials (`officials`)

We are also building the history of ÍRA's officials (who was formaður, gjaldkeri, … and when). Every file
has a top-level `officials` list (`[]` if your pages name none). Record each person who **explicitly** holds
or held a club office according to your pages:
- the masthead/colophon or board list (`source: "haus"`): stjórn, ritstjóri, QSL-stjóri, etc.;
- annual meeting reports, election results, board announcements (`source: "aðalfundur"`);
- any other article that states it, e.g. history pieces, obituaries ("var formaður félagsins 1951–1955"),
  "fráfarandi gjaldkeri" (`source: "grein"`).
Fields:
- `name`, `callsign`: as for people (nominative, same filling-in rules; one of them may be null).
- `role`: exactly one of `formaður`, `varaformaður`, `ritari`, `gjaldkeri`, `meðstjórnandi`, `varamaður`
  (varastjórn), `ritstjóri` (of CQ TF or another ÍRA publication), `QSL-stjóri`, `stöðvarstjóri`
  (club station TF3IRA etc.), `VHF-stjóri`, `prófnefnd`, `endurskoðandi`, `heiðursfélagi`, `annað`
  (any other office or committee: DX-stjóri, umsjón QTC, fulltrúi hjá IARU, nefndir, …).
- `role_text`: the office as printed, in Icelandic, nominative (e.g. "formaður", "ritari og QSL-stjóri"
  → two entries with role_text each, "DX-stjóri", "fulltrúi ÍRA hjá IARU Region 1").
- `year`: the year the person held the office according to this source; for the masthead and current
  board, the issue's year; for an election, the year of the meeting; for history/obituaries, the year(s)
  stated. `year_end`: the last year if the source states a range, else `null`. If no year can be
  determined from the text, skip the entry.
- `page`: the PDF page where it is stated.
Only offices of ÍRA (and its publications, stations and committees), not of other clubs or employers.
Do not infer offices; "TF3AB sá um QSL-stofuna" counts, "TF3AB hjálpaði til" does not. The same person
and office stated on several pages of your range → one entry (the clearest source).

## Points for review (`review`)

Every file has a top-level `review` list (`[]` if nothing needs a human look). It feeds a list of open
questions for club members who remember the old days, so write each point so that someone who has only the
PDF can understand and answer it. One entry per point:
- `page`: the PDF page it concerns, or `null` if it concerns the whole issue.
- `kind`: exactly one of
  - `ólæsilegt`: text or a list you could not read (bad scan, no text layer, sideways page), so it is missing
    or only summarised;
  - `ósamræmi`: the source contradicts itself or the ira.is listing (two callsigns for one person, a printed
    issue number that differs from the label you were given, a date that cannot be right, …);
  - `óvíst`: a guess you made: an author from initials or a sign-off, a person matched to a callsign from
    context, an office you were unsure counts;
  - `leiðrétt`: a misprint or text-layer error you corrected (give the printed form → your form);
  - `annað`: anything else a reviewer should know.
- `text`: in Icelandic, one or two sentences: what, where (article title), and the question if there is one.
Do not list routine things (ads skipped, columns split as the brief says). Points you put in `review` need not
be repeated in `notes`.

## Vocabulary (`terms`)

We are also collecting a dictionary of Icelandic radio-amateur language from CQ TF (it goes into the
term database "idord" as its own collection, with the issue and page of every word). Every file has a top-level
`terms` list (`[]` if your pages have none). While you read, note every word or expression **that a general
Icelandic dictionary would lack, or get wrong for radio**:
- **technical terms**: radio, electronics, antennas, propagation, operating, licensing, old and new
  ("standbylgja", "lampi" (= electron tube), "sveiflugjafi", "viðtæki", "bráðabirgðaleyfi");
- **jargon and slang** of radio amateurs: nicknames for gear and people, joking words, club talk, jargon forms of
  band names ("6 metrarnir", "tveggja metra bandið");
- **loanwords** (Danish, English, …) used in Icelandic text, whether Icelandicised or not ("kóax", "transceiver");
- **abbreviations, Q-codes and CW shorthand used as words in Icelandic sentences** ("QSO", "73", "að QSY-a",
  "QRP-stöð"), and Icelandic abbreviations of technical words;
- **institutions and organisations, and radio clubs**, with or without an abbreviation, in the form printed
  ("P&S", "Póst- og símamálastofnun", "PFS", "ITU", "IARU", "Í.R.A.", "DARC", "ARRL");
- ordinary words with a **special radio meaning** ("hlusta", "heyrast", "skilyrði" in the sense of propagation).

Skip: everyday words used in their everyday sense, names of people and places, companies, products and model
numbers, callsigns, plain band names ("80 m"). A word that appears in almost every issue (loftnet, sendir) still
goes in, once per file; repeated use across years is what dates a word.

**If in doubt, include the word.** An entry with little information is better than none: entries you are unsure
about (is it unusual? what does it mean here?) get `"check": true` and are completed by a later pass.

One entry per distinct term per file (the clearest example), fields exactly:
```json
{"term": "standbylgja", "variants": ["standbylgjuhlutfall"], "en": ["standing wave"], "kind": "tækniorð",
 "meaning": "Bylgja sem myndast í fæðilínu þegar loftnet og lína eru ekki samstillt.",
 "quote": "Standbylgjan á 80 m var of há, svo loftnetið var stytt.", "page": 7, "check": false}
```
- `term`: the headword in dictionary form (noun: nominative singular, or plural if it only occurs as a plural or as
  a jargon plural such as "6 metrarnir"; verb: infinitive without "að"; adjective: masculine nominative singular), in
  the spelling the issue uses (old spellings such as "z" are valuable, do not modernise them). Case as in normal
  running text (lowercase except abbreviations and names of institutions).
- `variants`: other spellings or closely related forms printed in your pages (not regular inflections); `[]` if none.
- `en`: English equivalent(s); from the text if it gives them, otherwise the standard English term you know.
  `[]` if there is none (e.g. purely Icelandic slang).
- `kind`: exactly one of `tækniorð`, `slangur`, `tökuorð`, `skammstöfun`, `stofnun` (institutions, organisations,
  clubs), `annað`.
- `meaning`: in Icelandic, one short sentence (at most ~200 characters): what it means **as used here**, written so
  that a reader of a public dictionary understands it. You may add general knowledge beyond the text:
  - **common, safe radio knowledge** (73 = kveðja, SSB = einhliðarbandsmótun, RST = læsileiki/styrkur/tónn,
    WARC = ráðstefna ITU): fine, `check` stays false;
  - **specific or uncertain facts** (what a licence class such as "A-leyfi" covered, which body held exams in which
    years, dates, numbers, Icelandic conditions, what an abbreviation of an Icelandic institution stands for when the
    text does not say it): allowed, but set `check` to true;
  - if you do not know, write `""` and set `check` to true. Never present a guess as fact.
- `quote`: a short verbatim excerpt (at most ~200 characters) from your pages showing the word in use; you may fix
  text-layer errors (broken line breaks, swapped letters) but not the author's spelling.
- `page`: the PDF page of the quote (within your range); the issue is the file's `issue`.
- `check`: `true` if the entry needs a later look: meaning empty, uncertain, or resting on specific facts not in the
  text (see `meaning`), unsure the word belongs, form of the headword unsure. Otherwise `false`.

## What counts as an article

- Every titled piece of content of a paragraph or more gets its own entry: editorials, president's
  columns, news items, technical articles, reports, minutes, interviews, obituaries, letters, contest results,
  lists (e.g. new members, new licences) and so on.
- A sequence of very short untitled notes that clearly belong together (e.g. "Molar", "Smáfréttir",
  "Frá stjórninni") → one entry.
- **Skip**: table of contents, colophon/masthead, commercial ads, blank forms/log sheets (mention them in the `notes`
  of the related article), cartoons, and one-line notices (e.g. "Gjaldkeri minnir á félagsgjöldin").
  A reproduced exam or quiz IS content (`námskeið`).
- **Cover photo** whose caption names people: one entry, title "Forsíðumynd: <short description>",
  `title_inferred: true`, type `annað`, everyone named in `mentioned`. Also summarise it in `issue_meta.note`.
- **Long umbrella columns** (e.g. "Félagsstarfið", "Frá stjórninni", diary-style club news over many pages):
  every sub-section with its own heading or a clearly separate topic of substance (an obituary or death notice,
  award winners, contest results, an event report, a technical item) gets its OWN entry with its own type.
  Short routine items stay together in the umbrella entry. Search by type (e.g. all `minning`) depends on this.
  The umbrella entry keeps the column's title and page span, but its summary, people and callsigns cover ONLY the
  routine leftovers, never the split-off items (each piece of text is described in exactly one entry). If nothing
  is left over, omit the umbrella entry.
- An article continued on a later page ("framhald á bls. 14") → one entry; `pdf_page_end` = last page it
  runs on (ignore the gap). If it continues on an EARLIER PDF page, keep `pdf_page_end` = the last page of the
  first part and say where it continues in `notes`.
- A recurring column that appears in several places in the same issue (e.g. "QRM…QTC" on pp. 3, 13 and 15) →
  one entry from its first to its last page, unless the parts are on clearly different topics.
- Order entries by `pdf_page_start`.

## Fields

- **title**: the title as printed, corrected for case (e.g. "R E F A V E I Ð A R" → "Refaveiðar").
  If there is no title, or the "title" is just a greeting ("Kæru félagar!"), write a short descriptive
  Icelandic title and set `title_inferred: true`.
- **type**: exactly one of:
  - `leiðari`: editorial, president's or editor's column
  - `félagsstarf`: club news, board/annual meetings, minutes, annual reports, finances, club station, premises
  - `tækni`: technical articles, construction, antennas, equipment, software, reviews
  - `keppnir`: contests, field days, útileikar, results, awards/diplomas (viðurkenningar)
  - `dx`: DX, DXpeditions, conditions/propagation, QSL, logbooks and DX activity
  - `viðtal`: interviews and portraits of people
  - `saga`: history and reminiscences
  - `minning`: obituaries, memorials (minningargreinar, andlát, silent key)
  - `reglur`: regulations, licences, the regulator (Póst- og símamálastofnun, PFS, Fjarskiptastofa), IARU/ITU/WRC matters, frequency allocations
  - `námskeið`: courses, exams, education, youth programmes (YOTA)
  - `frásögn`: travel stories, expeditions, activities, events in Iceland and abroad (that fit nothing above)
  - `tilkynning`: announcements, notices, calendar, classified ads (smáauglýsingar), new members
  - `annað`: anything else
- **summary**: 1–3 sentences, at most about 350 characters, written in clear, plain Icelandic. Say what the
  article is ABOUT and the most important facts (what, who, when, where, results). No "Í þessari grein…"
  filler. Do not make anything up; if the text is damaged or unclear, say so in `notes`, not in the summary.
- **authors**: the author(s) as signed/stated. Look for the signature at the end
  ("73, Jónas Bjarnason, TF3JB"), a byline, or "eftir …". `role`: `höfundur`, `þýðandi`, `ljósmyndir`
  or `samantekt`. If nothing names an author, use `[]`; do NOT guess.
  An editor's short intro to someone else's article does not make the editor an author.
  A **letter** (bréf, lesendabréf, kveðja from a member or listener) is authored by its writer: put the
  writer in `authors` (`höfundur`), even when the editor introduces or quotes it. A letter is type
  `annað` or the type of its subject, never `viðtal` (that is only for interviews/portraits).
  A translator/adapter is an author with role `þýðandi`; the original writer (if named) is also an author
  (`höfundur`); someone named only as the designer of a device or as a source goes in `mentioned`.
- **Filling in names/callsigns** (authors AND mentioned): you may complete a name or callsign, or a person
  referred to only by role ("formaðurinn", "ritari"), from **the same issue** when it is clear
  (e.g. signed "TF3JB" + the masthead says "Jónas Bjarnason, TF3JB"). NEVER from your own general knowledge.
  If only a first name or nickname is given ("Yngvi", "Kalli"), write it as given. `name` or `callsign` may be
  `null`, but not both. `name` is always a person's name, never a callsign.
- **mentioned**: people mentioned in the article (not the authors; an author is never also in `mentioned`). Every person by name and/or callsign,
  Icelandic or foreign, including people in lists (new members, contest results, board members).
  Do not list countries, organisations, companies or radio stations without a person as people.
  For a very long list (more than about 60 people, e.g. a full member register) include
  everyone anyway; the index needs them.
- **NAMES MUST BE IN THE NOMINATIVE (nefnifall)**. The text declines names: "þakkir til Jóns Björnssonar"
  → `"Jón Björnsson"`, "Kristins Andersen" → `"Kristinn Andersen"`, "Óskars Sverrissonar" → `"Óskar Sverrisson"`.
  This is very important for search. Write full names as fully as the text allows.
  Fix obvious spelling errors from the text layer (e.g. a broken line break in the middle of a name).
- **callsign**: always in UPPERCASE, Ø → 0, without a portable prefix/suffix (`TF3JB/P` → `TF3JB`,
  `TF/DL1ABC` → `DL1ABC`). `null` if unknown. One person = one entry; if the article gives both name and callsign
  for the same person, put them in the same entry. A person with several callsigns ("TF3GW/TF1GW",
  "OH2LAK/TF3EY", "TF3M, TF4MM") still gets ONE entry: use their own Icelandic home callsign if clear, otherwise
  the first one; the others go in `callsigns`.
  Listener numbers (e.g. "TF3-035") are not callsigns: person `callsign: null`, but keep the number in `callsigns`.
  Text-layer errors (l/I/1, S/5, O/0 swapped): correct them when obvious; if you cannot tell, leave the callsign out
  and list it in `notes`.
  Icelandic callsigns that end in an extra **N** or **T** (TF3USN, TF3BJT) are probably a licence class
  (novice etc.), not a misprint: keep them as printed, even if the same person has the shorter callsign elsewhere.
- **callsigns**: ALL callsigns in the article (people, clubs, special event stations, DXpeditions, beacons), deduplicated, UPPERCASE.
  It must also include the callsign of every person you list in `authors`/`mentioned` (the validator checks this).
  Here you may keep special event callsigns as written (e.g. `TF3IRA`, `TF3YOTA`, `TF100IRA`).
- **tags**: 2–8 Icelandic keywords in lowercase (except proper names/abbreviations): topic, bands ("80 m", "2 m"),
  modes ("CW", "SSB", "FT8"), equipment, places, events ("CQ WW", "útileikar", "vitahelgi").
  Prefer common, consistent words: "loftnet", "keppni", "aðalfundur", "stjórnarfundur", "félagsaðstaða",
  "QSL", "skilyrði", "smíði", "magnari", "viðtæki", "sendir", "gervitungl", "EME", "neyðarfjarskipti".
- **pdf_page_start / pdf_page_end**: the PDF page numbers from the `=== SÍÐA n ===` markers.
- **printed_page_start**: the page number printed in the magazine layout, if you can see it (headers/footers such as "- 2 -" or "4  CQ TF"),
  otherwise `null`. Not page numbers added by whoever scanned it. Do not guess; often it is just the PDF page number, but only write it if you see it.
- **confidence**: `high` | `medium` | `low`: how sure you are about the entry overall (text damaged, author uncertain, …).
- **notes** (in Icelandic): brief notes for the person reviewing (e.g. "Text partly damaged", "Author is likely X but not stated").
  Empty string otherwise.

## Page ranges (large issues)

If you were given a page range, e.g. pages 31–60 of an issue:
- You **own the articles that START** in your range. Read on past the end of the range as far as needed
  to finish an article that starts inside it.
- Skip an article that started before your range (another agent owns it); look back a page or two if you
  are not sure whether the first article starts in your range or continues from before.
- `"pages": [31, 60]` in the file.

## Quality

- Accuracy over volume. Read the text; do not invent authors, dates or facts.
- Check before you finish: are all names in the nominative? Are all people in the article in `mentioned`?
  Are the callsigns in UPPERCASE? Is the summary in Icelandic and about the article itself?
  Did you collect the `terms` as you read?
- Put everything a human should check in `review` (see above). When you finish, report: file(s) written,
  number of articles and the number of `review` points (1–3 lines). Do not repeat the data in your report.
