# PlaceWidth Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Complete offline fictional decimal place-value worksheet. Learners group nonnegative number cards by decimal digit count, identify each digit and its place-value term, identify width interval endpoints and count unit additions to the next digit width. Original ContextParcel supplies only its elementary decimal digit-width function, SW-11-06 Context assembly historical lineage, no data or assembly decisions. Distinct from Millionth Cards' fractional scaling and DecimalAlias equality of decimal spellings; this is integer place decomposition and width-group arithmetic. No actual identities, counts from real records, model, forecasting, estimation, retrieval, budget selection, network or source pipeline.
## Start
Python 3.10+ standard library; local extraction:
```
python -B placewidthcards.py build EXAMPLE.json lesson.zip
python -B placewidthcards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only, no overwrite. Verify reconstructs original input's packet and compares exact bytes and expected pin. Same runtime/ZIP implementation recommended. Regular local files only; no symlink; shared8 MiB cap before output. Exit0 success,2 malformed/mismatch. Retain source and printed digest.
## Input
Strict UTF-8 JSON <=64 KiB; schema stackweft.placewidthcards.lesson.v1, title printable trimmed1–120, cards1–32. Each card id unique starts lowercase ASCII letter then lowercase letters/digits/hyphens1–32 chars; numbers list0–12 integers0–999. Duplicates and empty list allowed. Unknown/duplicate fields, bool, float, strings or negative numbers rejected.
```json
{"schema":"stackweft.placewidthcards.lesson.v1","title":"Invented place values","cards":[{"id":"x","numbers":[0,9,10,99,507,999]}]}
```
Width w is ordinary decimal digit count; zero has width1. Interval starts0 for width1 otherwise10^(w−1), ends10^w−1. Steps to next width =10^w−n. Digits are most-significant first including interior zeros; place terms sum to original. Example507 width3 digits[5,0,7], terms[500,0,7], interval100–999, 493 additions reach1000. Zero width1 interval0–9,10 additions to next width. 999 moves to next in one. Group original one-based positions into all three widths including empty.
Packet lesson.json exact source, report.json, worksheet.txt unanswered literal, separate answer-key.txt and manifest.json four hashes. Report schema/title/credit/source_sha256/native_fragment_sha256/cards; card id,entries(position,number,width,digits,place_terms,lower,upper,steps_to_next_width), groups mapping width-string to positions and counts. Exact integer arithmetic only.
## Qualification and origin
Five optimized tests,1,000 independent two-number threshold/repeated-count place-value references covering every allowed integer (2,000 individual values), native CLI replay and malformed, example. Original ContextParcel exact pure digit-width fragment, MIT and historical NOTICE/canonical attribution retained; original data/commands not used and no historical parent implementation included. Private staging pending independent review.
