# SixtyPlace Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

An offline invented-number mathematics worksheet exploring base-60 place digits (weights 3600, 60 and 1), reconstruction, successor and carries. Unlike decimal PlaceWidth (digit width and next decimal boundary), HexPlace (two hex symbols), and ClockCards (offset timestamp equivalence), this teaches three-place sexagesimal integer arithmetic with explicit carry witnesses. The colon-separated notation is digit notation only, not an actual clock, calendar, trip or schedule. Historical Interline supplies only one exact pure formatting statement; no original transport, routing, timing, actual records, network or operational behavior.

## Start
Python 3.10+ standard library; extract locally:
```
python -B sixtyplace.py build EXAMPLE.json lesson.zip
python -B sixtyplace.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only, no overwrite; exact replay reconstructs packet from independently retained source and expected pin. Same runtime/ZIP implementation recommended. Regular local files, no symlink, shared8 MiB packet limit before writing. Exit0 success,2 malformed/mismatch.

## Input
Strict UTF-8 JSON <=64 KiB. Schema stackweft.sixtyplace.lesson.v1; printable trimmed title1–120; cards1–32. Unique lowercase ASCII id1–32 starts with letter then letters/digits/hyphens. Number exact integer0–43,199. Unknown/duplicate fields, booleans, floats, nonfinite values and bounds violations rejected.
```json
{"schema":"stackweft.sixtyplace.lesson.v1","title":"Invented base-60 cards","cards":[{"id":"x","number":3599}]}
```
For number n, high=floor(n/3600); middle=floor(n/60) mod60; low=n mod60. The digits appear as two decimal characters each, separated by colons. Weighted place values are [3600*high,60*middle,low]. Their sum reconstructs n. Successor n+1 uses the same calculation. Changed places are one-based high/middle/low positions1,2,3. Low carry occurs when original low=59; middle carry additionally requires middle=59. Example n3599 gives 00:59:59, place values0,3540,59; next 01:00:00 =3600, all three places change, both carries true. For n59, 00:00:59→00:01:00, places2,3 change, low carry only. At n43199 the successor43200 is intentionally allowed as an answer, not an input. No physical unit, actual time or measurement.

Packet includes exact lesson.json, report.json, unanswered literal worksheet.txt, separate answer-key.txt and manifest.json four hashes. Report schema/title/credit/source_sha256/native_fragment_sha256/cards. Each card id,number,current,successor,successor_number,changed_places,low_carry,middle_carry. Each current and successor has notation,digits,place_values,reconstructed; exact integers, booleans and display string.

## Qualification and origin
Five native tests with assertions enabled, all 43,200 independent enumerated digit-counter cases, actual CLI replay, malformed and output guards. Historical Interline exact one statement, original MIT/NOTICE and canonical attribution. No original source data/operational functions. See PROVENANCE.md.
