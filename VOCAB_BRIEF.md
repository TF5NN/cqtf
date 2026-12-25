# Instructions for collecting vocabulary from older CQ TF issues

**CQ TF** is the newsletter of Íslenskir radíóamatörar (ÍRA), 1964–2026. The articles in these issues are already
indexed. Your only job is the **vocabulary**: read the pages you are given and list the radio words in them.
Do not collect callsigns, names of people or article headings, and do not summarise anything.

Project root: `/home/tf5nn/Work/cqtf-index`

## Input and output

- `text/<issue id>.txt`: the text. `=== SÍÐA n ===` marks the start of **PDF page n**. Your prompt gives the line
  range of your pages: read all of it with the Read tool (offset/limit) and skip nothing, ads included.
- `pageimg/<issue id>-p<n>.png`: pages without a text layer. Your prompt lists the ones in your range; look at each.
- If the text layer of a page is too scrambled to read, run
  `python3 scripts/vocab.py page <issue id> <n>` and Read the PNG it names. Run commands one at a time, exactly so.
- Do not open anything in `data/articles/`; you do not need it.

Write one word file per job line, at the path given in the prompt, in exactly this form (`[]` if there are no words):

```json
{"issue": "<issue id>", "terms": [ … ]}
```

Then run `python3 scripts/vocab.py check <word file>` and fix what it reports until it prints `OK`. It also compares
every quote with the text of its page. Fix the quote or the page number if a warning is right; leave it if the words
really stand there (read from the image, or the text layer is damaged). Write no other files or scripts.

## What to collect

We are collecting a dictionary of Icelandic radio-amateur language from CQ TF (it goes into the
term database "idord" as its own collection, with the issue and page of every word). While you read, note every
word or expression **that a general Icelandic dictionary would lack, or get wrong for radio**:
- **technical terms**: radio, electronics, antennas, propagation, operating, licensing, old and new
  ("standbylgja", "lampi" (= electron tube), "sveiflugjafi", "viðtæki", "bráðabirgðaleyfi");
- **jargon and slang** of radio amateurs: nicknames for gear and people, joking words, club talk, jargon forms of
  band names ("6 metrarnir", "áttatíu metrarnir");
- **loanwords** (Danish, English, …) used in Icelandic text, whether Icelandicised or not ("kóax", "transceiver");
- **abbreviations, Q-codes and CW shorthand used as words in Icelandic sentences** ("QSO", "73", "að QSY-a",
  "QRP-stöð"), and Icelandic abbreviations of technical words;
- **institutions and organisations, and radio clubs**, with or without an abbreviation, in the form printed
  ("P&S", "Póst- og símamálastofnun", "PFS", "ITU", "IARU", "Í.R.A.", "DARC", "ARRL");
- ordinary words with a **special radio meaning** ("hlusta", "heyrast", "skilyrði" in the sense of propagation).

Skip: everyday words used in their everyday sense, names of people and places, companies, products and model
numbers, callsigns, article headings as such, and **plain band names in any wording** ("80 m", "80m svið",
"40 metra bandið", "2m band"): only true jargon forms ("40 metrarnir") go in. A word that appears in almost every issue (loftnet, sendir) still
goes in, once per word file; repeated use across years is what dates a word.

**If in doubt, include the word.** An entry with little information is better than none: entries you are unsure
about (is it unusual? what does it mean here?) get `"check": true` and are completed by a later pass.

One entry per distinct term per word file (the clearest example), fields exactly:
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
