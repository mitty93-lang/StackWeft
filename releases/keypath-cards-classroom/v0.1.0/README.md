# KeyPath Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Offline fictional label notation worksheet in which learners distinguish one-part base marks from two-part child marks, group the latter by first part, and record original positions and duplicate marks. LexBridge's exact original MIT lexical regex assignments define the narrow symbolic lesson. StackWeft SW-16-05 Language translation lineage, educational notation subset only; no translation, language evaluation, models, actual UI/Fluent parsing or source messages. Distinct from OrdinalShapes' numeric spans and TagSet's normalization/set comparison: case-sensitive base/child positional grouping, with no case fold or real identity.

## Start
Python 3.10+ standard library; local extraction:
```
python -B keypathcards.py build EXAMPLE.json lesson.zip
python -B keypathcards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only, no overwrite. Verify compares source's exact rebuilt bytes to retained packet and printed pin. Same Python/ZIP implementation recommended. Regular local files only, no symlink. Shared8 MiB cap checked before output. Exit0 success,2 malformed/mismatch.

## Input
Strict UTF-8 JSON <=64 KiB. Schema stackweft.keypathcards.lesson.v1; printable trimmed title1–120, cards1–32; each unique ASCII id starts lowercase letter then lowercase letters/digits/hyphens, 1–32. Marks list0–12 strings0–14 characters from A,B,a,b,0,1,dot,hyphen. Empty and malformed shapes are valid exercise material; outside alphabet rejects input. Unknown/duplicate fields rejected.
```json
{"schema":"stackweft.keypathcards.lesson.v1","title":"Invented marks","cards":[{"id":"x","marks":["A","A.B","A.B","a.B","0A","A..B"]}]}
```
Each part starts letter and has zero or more letters/digits/hyphens. One part is base, two parts with single separating dot are child; all others shape other. Case matters, trailing hyphen is part of original accepted grammar. Record group by base even when no standalone mark exists; this is a positional exercise, not a validity dependency. Example positions2,3 duplicate A.B; group A base1, child B positions2,3; lowercase a group child B position4, other positions5,6.
Packet includes lesson.json exact source, report.json, worksheet.txt unanswered literal plain text, answer-key.txt separate and manifest.json hashes. Report schema/title/credit/source_sha256/native_fragment_sha256/cards; each id,entries (position,mark,shape,base or null,child or null), groups mapping base to base_positions and children mapping child string to position list, duplicate_marks and other_positions. All positions one-based. No actual identifiers, source fetching, model, rendering, network or operational validation.

## Qualification and origin
Five optimized native tests including 1,555 independent direct lexical and grouping cases, native CLI replay, malformed and literal worksheet controls. Historical source/rights exact MIT and original NOTICE, canonical grant and source provenance. Historical NOTICE refers to its historical package; no third-party Mozilla corpus or translated messages included here. Private only.
