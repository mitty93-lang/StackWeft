# AlnumRun Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

A complete offline fictional character-run worksheet. Divide each invented row into maximal letter or digit runs with original one-based coordinate witnesses, distinguish explicit separators from transitions between types, and count runs. Fold A/B to lowercase and join runs with one space. The historical DeskPhrase SW-30-03 lineage supplies only the isolated pure letter/digit expression; no phrase classification, timer, date, clock, queue, agents or actual assistant capabilities. Distinct from TokenPattern's word scanning, OrdinalShapes' complete numeric forms and SpacingCards' whitespace-only compression: adjacent letters/digits are separate even when no separator is present. No actual text, records, model, intent or external action.
## Start
Python 3.10+ standard library, local extraction:
```
python -B alnumruncards.py build EXAMPLE.json lesson.zip
python -B alnumruncards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only; no overwrite. Verify reconstructs exact packet from independent original source and expected pin. Same runtime/ZIP implementation recommended. Regular local files only, no symlink, shared8 MiB cap checked before write. Exit0 success,2 malformed/mismatch. Retain source and printed pin separately.
## Input
Strict UTF-8 JSON <=64 KiB. Schema stackweft.alnumruncards.lesson.v1, printable trimmed title1–120; cards1–32. Card id unique lowercase ASCII starts letter then letters/digits/hyphens1–32; row string0–24 from A,B,a,b,0,1, space, dot, comma, hyphen. Unknown/duplicate fields, line/control characters, arbitrary text and other symbols rejected. Empty or separators-only row permitted.
```json
{"schema":"stackweft.alnumruncards.lesson.v1","title":"Invented runs","cards":[{"id":"x","row":"AB01b-10A, B"}]}
```
Each maximal letter/digit run of same type receives start/end original positions (one-based inclusive). Each separator position is listed individually. Example runs AB at1–2, 01 at3–4, b at5, 10 at7–8, A at9 and B at12. Separator positions6,10,11. Normalized "ab 01 b 10 a b"; letters4 runs, digits2, total6. Empty and punctuation-only have no runs and empty normalized result.
Packet lesson.json exact source, report.json, worksheet.txt unanswered literal, separate answer-key.txt, manifest.json four hashes. Report schema/title/credit/source_sha256/native_fragment_sha256/cards; card id,row,runs (start,end,literal,kind,normalized), separators, normalized, counts by run type, run_count,separator_count. No natural language understanding or operational action; this is a restricted symbolic notation exercise.
## Qualification and origin
Five optimized tests, 3,906 independent literal run-scanning references, native original expression consistency, actual CLI replay and malformed controls. Historical MIT and original NOTICE/canonical attribution and exact source fragment. Historical dataset rights referenced only; no source utterances, model, parent action logic or full historical code. Private staging pending independent review.
