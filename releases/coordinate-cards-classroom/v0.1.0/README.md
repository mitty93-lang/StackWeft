# Coordinate Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Offline fictional finite-row notation worksheet. Convert a small invented row to its nonzero [index,value] representation, check a separately authored proposal, and recover a second row only when its coordinates satisfy the explicit arithmetic rules. Compare actual differences. Original SparseLoom supplies only the ordinary chain inequality for ordered coordinate positions; StackWeft SW-06-02 historical lineage, purely educational finite arithmetic. No model, sparse feature processing, training, inference, real dataset, optimization, arbitrary data encoding or provider/runtime parity. Distinct from earlier row-change comparisons and number-run sets: explicit representation of zero-valued positions and ordered nonzero coordinates for one invented row.
## Start
Python 3.10+ standard library, extracted locally:
```
python -B coordinatecards.py build EXAMPLE.json lesson.zip
python -B coordinatecards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only; no overwrite. Verify reconstructs exact bytes from original lesson and compares expected pin. Same Python/ZIP implementation recommended. Regular local source/packet files only; no symlink; shared8 MiB packet cap before write. Exit0 success,2 malformed/mismatch. Keep independent source and digest.
## Input
Strict UTF-8 JSON <=64 KiB; schema stackweft.coordinatecards.lesson.v1; printable trimmed title1–120; cards1–32. Each card id unique lowercase ASCII starts letter then letters/digits/hyphens1–32. Row has1–8 integer values0–5. Proposed list0–8 pairs [index,value], index integer −1..8, value0–5. Within these broad bounds, invalid coordinate choices become exercise findings; other syntax rejects entire lesson. No actual data. Unknown/duplicate fields, booleans/floats rejected.
```json
{"schema":"stackweft.coordinatecards.lesson.v1","title":"Invented row","cards":[{"id":"x","row":[0,2,0,3],"proposed":[[1,2],[3,3]]}]}
```
Coordinates are zero-based; proposal occurrence position is one-based. Canonical representation uses each nonzero value once at increasing index. Proposed indices must be in row bounds, strictly greater than the immediately previous proposed index (prior −1 initially), and values must be nonzero. Findings outside, not_increasing (only checked for in-bounds index) and zero_value. Check all proposal entries without repair. Any finding means recovered, differing_indices and exact_match null. Otherwise fill omitted positions with zeros and insert values; compare to original row.
Example [0,2,0,3] canonical [[1,2],[3,3]], zero indices0,2; proposal matches exactly. [1,2,0] with [[0,1]] valid but recovers [1,0,0], differing index1, exact_match false. All-zero row empty proposal valid. No real compression or validation process.
Packet lesson.json exact source, report.json, worksheet.txt unanswered literal, separate answer-key.txt, manifest.json four hashes. Report schema,title,credit,source_sha256,native_fragment_sha256,cards; each id,row,proposed,expected,zero_indices,nonzero_count,sum_values,issues (position,reasons),recovered,differing_indices,exact_match. All exact small arithmetic.
## Qualification and origin
Five optimized tests, 6,075 independent dictionary reconstruction and adjacent-order reference cases, actual CLI, malformed controls and exact packet replay. Historical original MIT and NOTICE/canonical credit, exact pure inequality fragment; historical source provenance linked, no model/corpus or entire original implementation. Private staging pending independent review.
