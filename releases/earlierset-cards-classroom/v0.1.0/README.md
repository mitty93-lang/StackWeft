# EarlierSet Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Offline fictional finite-symbol worksheet: for each position of one fixed authored A–D sequence and its declared required symbol set, list earlier symbols, find present and missing required symbols, and split missing symbols into those occurring strictly later and those not occurring later. Repeated symbols allowed. Original LessonWeave Planner SW-20-05 supplies only its first-party ordinary prefix-set difference expression, not the curriculum planner, actual scheduling or dependency traversal. Distinct from ParallelOrder's comparing two sequences and TagSet's static canonical sets; here sets are recalculated for each original position. No learners, actual data, activity assignment, graph solving, scheduling, selection, optimization, policy/model/network or external action.
## Start
Python 3.10+ standard library; local extraction:
```
python -B earliersetcards.py build EXAMPLE.json lesson.zip
python -B earliersetcards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only; no overwrite. Verify reconstructs exact packet bytes with retained source and expected pin. Same Python/ZIP implementation recommended. Regular local files only, no symlink; shared8 MiB cap before output. Exit0 success,2 malformed/mismatch.
## Input
Strict UTF-8 JSON <=64 KiB; schema stackweft.earliersetcards.lesson.v1; printable trimmed title1–120; cards1–32. Unique ASCII id starts lowercase letter then letters/digits/hyphens1–32. Row list0–8 single A/B/C/D symbols; requirements list with same number of entries, each array0–4 distinct A/B/C/D symbols. Empty row/requirements allowed. Unknown/duplicate fields rejected; row repeats valid. No real identifiers.
```json
{"schema":"stackweft.earliersetcards.lesson.v1","title":"Invented prefix sets","cards":[{"id":"x","row":["A","B","A","C"],"requirements":[["B"],["A","C"],["A","D"],["A","B"]]}]}
```
At each one-based position, earlier = set of symbols strictly before current; present = required ∩ earlier; missing = required − earlier. Split missing by whether it appears strictly after current. Current symbol is excluded from both sides. Example position1 requires B, earlier empty, missing B, B later. Position2 requires A,C, earlier A, present A, missing C later. Position3 requires A,D, earlier A,B, present A, missing D not later. Position4 requires A,B, both present, missing none. One position has all present, three have missing. No alterations to row or recommendations.
Packet lesson.json exact source, report.json, worksheet.txt unanswered literal, answer-key.txt separate, manifest.json four payload hashes. Report schema/title/credit/source_sha256/native_fragment_sha256/cards; card id,row,requirements,entries(position,symbol,required,earlier,present,missing,missing_later,missing_not_later),all_present_count,missing_count. Sets displayed sorted except originally authored required order. Literal text only.
## Qualification
Five optimized tests,5,456 independent direct prefix/suffix slice arithmetic references, actual CLI and malformed controls, exact packet. Historical LessonWeave Planner first-party canonical attribution grant copied unchanged, source pins/rights and attribution recorded; only its pure prefix difference expression retained. No historical model, graph or planner implementation or fixtures. Private staging pending independent review.
