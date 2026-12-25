# ConcordanceCards Studio v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Purpose and users

An offline teacher-authored classroom study of how lexical retrieval rules produce different results on invented reading cards. Compare (1) any retained query token, (2) every query token with its required repetition count, and (3) a contiguous normalized-token phrase, with exact ordinal match positions. Teachers get a student worksheet and a separate answer sheet; no automatic learner tracking, model/ranking, real text corpus, source search, live query or inference. This covers a lexical classroom subworkflow of original SW-11-02 Hybrid retrieval; Elasticsearch SWO-0026 is the named catalogue market reference only, neither product parity nor actual hybrid or semantic functionality. Unlike ContextParcel, no answer or context selection; unlike PaperIndex, this is explicit search rule comparison and positional concordance, not authored subject taxonomy.

## Install and run

Extract to a writable local directory. Python 3.10+ standard library. No account, network or dependency. Windows can substitute py -3.

    python -B studio.py review examples/lesson.json
    python -B studio.py build examples/lesson.json lesson.zip
    python -B studio.py verify examples/lesson.json lesson.zip

Extract the resulting packet offline. Open worksheet.html separately for learners and answer-key.html for the teacher. Example queries blue green, blue blue, green tiles and yellow stars compare four fictional passages. Query blue green matches any/all in a,b,c; contiguous token phrase matches a,c at normalized positions 1,2 respectively. Query repeated blue blue matches any in a,b,c, all in a,c and phrase only c at position1. Query yellow stars matches any in a,d, all and phrase nowhere. Actual original token function lowercases, matches the ASCII regex [a-z][a-z0-9_]{1,39}, and removes its original fixed stopword vocabulary; it is not literal source-substring searching (blue and green becomes consecutive retained tokens). No locale-aware spelling, stemming, Unicode linguistic or semantic matching claim.

## Authoring and architecture

Lesson JSON exact fields title, passages, queries, trimmed printable titles max120 chars. Passages 1–24 each id/text max400 chars; queries 1–16 each id/query max100 chars. Unique lowercase ASCII identifiers per roster, length1–32. Native token sequences nonempty and max100 per item. Use fictional ordinary short reading excerpts only; no real documents, identifiers or private text. Duplicate keys, unknown fields, invalid Unicode, controls, malformed JSON, overbound input and empty normalized queries or passages hold. Input limit40 KB.

Authored JSON → exact upstream source pin verification → native lexical tokenizer → direct Counter multiplicity and contiguous slice rule plus explicit positions → source-bound report and separate static HTML outputs. Any means at least one unique query token occurs; all means each occurs at least its query count; phrase means a contiguous normalized sequence in the same order, including repetitions. Positions are one-based ordinal retained-token indices, not raw character positions. All modes are computed for every query and passage in authored order; no ranking, score or automatic content retrieval beyond the supplied invented lessons. The answer reports matching indices and complete mode truth values. Original tokens() only called, no model routine or source corpus loaded.

## Output and commands

review SOURCE prints structured report JSON without creating a packet; build SOURCE OUTPUT creates fresh local ZIP; verify SOURCE PACKET regenerates full packet from independently retained exact lesson bytes and compares all bytes. Output includes source.json exact original data, report.json source hash, normalized tokens, three mode classifications, ordinal positions and exact matching passage lists; worksheet.html with blank answers and answer-key.html with modes/positions; manifest.json with payload digests. Static HTML escapes all authored content and uses text labels, captions and table headings. No external URL, script or automatic browser/print action. No browser or assistive technology qualification. Keep original JSON for verification, make revisions as new source/output paths; no database, background process or external actions. Exit 0 success; exit 2 on malformed input, occupied output, missing parent, symlink input/output or mismatched replay. A checksum is integrity evidence, not authenticity proof. Use ordinary writable folder and same runtime/compression library for deterministic rebuild.

## Tests and source rights

    sha256sum -c SHA256SUMS
    python -OB -m unittest -v
    python -OB package.py fresh.zip

New tests exercise original tokenizer, 3,472 literal independent multiplicity, phrase and position reference comparisons, actual CLI and altered archive rejection, malformed inputs, escaped markup, optimized root manifest symlink and omission guards. Complete mandatory source manifest and byte-identical archive build. Original LexWeft v0.1.0 source, historical data provenance and MIT preserved; corpus/weights excluded and no model invocation. Canonical additional attribution license applies to new work. See PROVENANCE.md. No public release in this candidate.
