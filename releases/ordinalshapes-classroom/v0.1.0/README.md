# OrdinalShapes Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

A complete offline fictional position-mark worksheet, separate answer key and exact replay packet. It teaches which numeric markings have a single, span or subindex shape, and which spans are increasing. Historical SyntaxWeft's original three pure regex assignments supply the classifications. This is a narrow educational notation subset of StackWeft SW-04-05 Data quality validation, distinct from TokenPattern's word token scanning, NumberRun's sets of covered cards and SyntaxWeft Editor's structural annotation correction. It handles invented marks only; does not load corpora, annotate language, check syntax trees, execute a model, validate actual documents or provide a complete format validator.

## Start
Python 3.10+ standard library. Extract:
```
python -B ordinalshapes.py build EXAMPLE.json lesson.zip
python -B ordinalshapes.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only, no overwrite. Verify rebuilds the packet with supplied original lesson and expected digest. Same Python/ZIP implementation recommended. Regular local files only, no symlink. Keep source and printed pin separately. Exit0 success, exit2 malformed or mismatch. Shared 8 MiB limit on packets, checked before output.

## Input
Strict UTF-8 JSON <=64 KiB; schema stackweft.ordinalshapes.lesson.v1, title printable trimmed 1–120, cards 1–32. Each card id unique lowercase ASCII starts letter, then letters/digits/hyphens, 1–32 chars; marks list1–12 each a string1–8 chars using only ASCII digits, hyphen and dot. Unknown/duplicate fields rejected. Marks may repeat for exercises.
```json
{"schema":"stackweft.ordinalshapes.lesson.v1","title":"Invented marks","cards":[{"id":"x","marks":["1","01","2-5","3-2","00.2","2.01"]}]}
```
## Method
Single requires positive integer notation without leading zero. Span requires two such integers separated by a hyphen; shape classification is distinct from strict increase. Subindex requires nonempty digits, dot, then positive integer without leading zero. The first component can be zero or leading-zero notation. Other is any permitted mark that matches none. These are historical lexical forms only, not operational validity rules; a decreasing span retains its shape. Example 1 single numbers [1], 01 other, 2-5 span [2,5] true, 3-2 span [3,2] false, 00.2 subindex [0,2], 2.01 other.
Packet lesson.json exact source, report.json, worksheet.txt unanswered literal plain text, answer-key.txt separate, manifest.json four payload hash pins. Report schema,title,credit,source_sha256,native_fragment_sha256,cards; each card id, marks array entries mark, shape, numbers, ordered (null except span). No network, real records, actual format validation, models or data redistribution.

## Qualification
Five optimized native tests, 3,905 independently enumerated character-string shape witnesses, example packet match, invalid guards and native CLI replay. Exact historical source lineage, MIT, NOTICE and original provenance in PROVENANCE.md/upstream alongside canonical attribution grant. No parent archive or derived corpus artifacts. Private staging; not yet published.
