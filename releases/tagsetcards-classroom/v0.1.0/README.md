# TagSet Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Offline fictional label-shape and set arithmetic worksheet. Compare two authored symbolic tag lists. Trim outer spaces and fold the two permitted capital letters, classify whether each original mark satisfies the grammar, record invalid positions and canonical duplicates, then compare accepted canonical sets. Original ShelfThread's pure label functions are retained verbatim. A limited classroom subset of StackWeft SW-16-04 Personal knowledge management, distinct from actual reading-note vaults, TagShape's language-tag notation, OrdinalShapes' numeric notation and MultiplicityCards' single-row counts. No actual notes, records, natural language corpus, metadata claims, model, suggestions or network.

## Start
Python 3.10+ standard library. Extract:
```
python -B tagsetcards.py build EXAMPLE.json lesson.zip
python -B tagsetcards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only; no overwrite. Verify compares rebuilt original-source packet with supplied pin. Same Python/ZIP implementation recommended. Retain source and pin separately. Regular local files only, no symlink. Shared8 MiB packet cap before write. Exit0 success,2 invalid/mismatch.

## Input
Strict UTF-8 JSON <=64 KiB; schema stackweft.tagsetcards.lesson.v1, printable trimmed title1–120, cards1–32. Each card id starts lowercase ASCII letter then letters/digits/hyphens1–32; left and right arrays each0–12 strings length0–16 with only A,a,B,b,0,1, space, hyphen. Unknown/duplicate fields rejected. Empty strings and malformed punctuation patterns intentionally report invalid positions; outside allowed alphabet rejects the lesson. Repeated and empty lists are valid fictional exercises.
```json
{"schema":"stackweft.tagsetcards.lesson.v1","title":"Invented labels","cards":[{"id":"x","left":[" A ","a","A-B","A  B",""],"right":["a","a-b","a b","-B"]}]}
```
## Method and outputs
Trim outer spaces; case-fold A/B; accept one or more alphanumeric groups separated by exactly one space or hyphen. Internal doubled separators and leading/trailing hyphens are invalid; empty after trimming invalid. Mark invalid positions one-based. Duplicate keys count repeated accepted canonical strings. Compare distinct accepted sets, with sorted intersection, exclusive left/right and union. Example left accepted a,a,a-b; right a,a-b,a b; intersection a and a-b; right only a b, left only empty. Invalid left positions4/5 and right4. A space and hyphen differ.

Packet lesson.json exact source, report.json, worksheet.txt unanswered literal, separate answer-key.txt, manifest.json four payload hashes. Report schema/title/credit/source_sha256/native_fragment_sha256/cards; card id,left,right,intersection,left_only,right_only,union. Each side marks (position,mark,canonical or null), distinct, duplicate_keys, invalid_positions. Strict offline fictional notation; no real identity resolution or linguistic correctness claim.

## Qualification and provenance
Five optimized native tests, 1,555 independent lexical scan and set-operation cases, native actual CLI replay and malformed guards. Exact original source and MIT/NOTICE/canonical attribution in PROVENANCE.md/upstream. Historical parent model, catalogue facts, vault and full implementation excluded. Private staging pending independent review.
