# PairTriangle Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

A complete offline invented-number mathematics worksheet for reading a triangular table of unordered pairs and expanding it into a symmetric square table. Learners identify the selected pair's stored row and column, check reversal, and reconcile counts and sums. Unlike PairMatrix's counting of ordered symbol occurrences, this is lookup and unfolding of directly supplied signed lower-triangle values, with no frequency computation or inferred relation. The exact native ShelfPair lookup statement under SW-18-03 is reused as classroom arithmetic only. No recommendation, ranking, real retail or commerce, model, data, actual records, network or other operational behavior.

## Start
Python 3.10+ standard library. Extract locally:
```
python -B pairtriangle.py build EXAMPLE.json lesson.zip
python -B pairtriangle.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only, no overwrite; exact replay uses separately retained source and expected pin. Same runtime/ZIP implementation recommended. Regular local files only; no symlink; shared 8 MiB packet limit before writing. Exit0 success,2 malformed/mismatch.

## Input
Strict UTF-8 JSON <=64 KiB, schema stackweft.pairtriangle.lesson.v1. Printable trimmed title1–120; 1–32 cards. Each unique lowercase ASCII id1–32 begins with letter then letters/digits/hyphens. Each lower_triangle is 2–5 rows: first empty, row i (one-based) contains i-1 integers -9..9. first and second are distinct integers1–number of rows. Extra/duplicate fields, nonfinite numbers, booleans, floats, invalid shape and equal pair rejected.
```json
{"schema":"stackweft.pairtriangle.lesson.v1","title":"Invented pairs","cards":[{"id":"x","lower_triangle":[[],[2],[-3,4]],"first":1,"second":3}]}
```
For selected one-based a,b, stored row max(a,b), stored column min(a,b). The reverse reads the same cell. For n rows the number stored is n(n-1)/2. Every stored value appears twice in an unfolded n by n table where diagonal entries are undefined (JSON null), not zero. Expanded off-diagonal count n(n-1), expanded sum twice stored sum. Example [[],[2],[-3,4]], pair1,3 stored row3 col1 value -3 reverse -3; expanded [[null,2,-3],[2,null,4],[-3,4,null]], stored count3 sum3; expanded count6 sum6. No diagonal is looked up, and negative or zero entries retain literal values.

Packet includes lesson.json exact source, report.json, unanswered literal worksheet.txt, separate answer-key.txt and manifest.json four hashes. Report schema,title,credit,source_sha256,native_fragment_sha256,cards; each card id,size,lower_triangle,first,second,stored_row,stored_column,value,reverse_value,symmetric_table,stored_cells,expanded_off_diagonal_cells,stored_sum,expanded_off_diagonal_sum. All counts/values exact integers except null diagonal. Source/pin verification on replay guards against unintended changes, not user identity or authorization.

## Qualification and origin
Five optimized native tests, 760 independently constructed literal dictionary/table cases across every ordered distinct pair for 2–5 rows and 19 signed value patterns. Actual CLI malformed/bounds, exact packet replay, wrong pin and no overwrite. Historical ShelfPair pure lookup fragment, original MIT and NOTICE, canonical attribution. No original model/fixtures or whole parent reused. See PROVENANCE.md.
