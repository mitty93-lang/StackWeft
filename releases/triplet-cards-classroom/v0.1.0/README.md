# Triplet Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Offline fictional symbolic string-window arithmetic worksheet. Pad one invented A/B/0/1 row with one space at either end, list every contiguous three-position window, then count distinct triplets and their multiplicities. Repetition after the first contributes to the repeated count. Original LexBridge supplies only its pure standalone three-character set expression, as a SW-16-05 educational string arithmetic subset. No real language, tokenization of actual data, model features or training/inference, ranking, retrieval, similarity, translated text, actual records or network. Distinct from KeyPath's label shapes, TokenPattern word token boundaries and SubstringPulse specified-query matching: every fixed-width window of a single invented row is enumerated, with boundary padding.

## Start
Python 3.10+ standard library, local extraction:
```
python -B tripletcards.py build EXAMPLE.json lesson.zip
python -B tripletcards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh local ZIP only; no overwrite. Verify compares exact rebuilt bytes with supplied original source and pin. Same Python/ZIP implementation recommended. Retain original source and printed pin separately. Regular local files, no symlink. Shared8 MiB packet cap before output. Exit0 success,2 malformed/mismatch.
## Input
Strict UTF-8 JSON <=64 KiB. Schema stackweft.tripletcards.lesson.v1; printable trimmed title1–120. Cards1–32, unique ASCII id starts lowercase letter then lowercase letters/digits/hyphens1–32. Row string0–24 from A,B,0,1 only. Empty row allowed. Unknown/duplicate fields rejected.
```json
{"schema":"stackweft.tripletcards.lesson.v1","title":"Invented windows","cards":[{"id":"x","row":"AAAAA"}]}
```
## Method
Pad with exactly one literal space on each side. Every length-three window starts one position later than previous. For row AAAAA, padded " AAAAA ", ordered windows " AA", "AAA", "AAA", "AAA", "AA "; frequencies1,3,1; total5; distinct3; repeated2. One-character row B has one window " B "; empty row has zero windows. Padded row positions are one-based. Frequency sum equals original row length. Use JSON string depictions to preserve literal edge spaces.
Packet lesson.json exact source, report.json, worksheet.txt unanswered literal, separate answer-key.txt, manifest.json four payload hashes. Report schema,title,credit,source_sha256,native_fragment_sha256,cards; each id,row,padded,windows (position,triplet),frequency (triplet string to count),window_count,distinct_count,repeated_occurrences. All finite invented arithmetic and literal text.
## Qualification and origin
Five optimized tests, 5,461 independent deque/Counter reference cases, example and actual CLI replay, invalid inputs. Historical source/rights MIT and unchanged original NOTICE, canonical grant and provenance. Historical NOTICE refers to original package and its separate third-party material; none redistributed or necessary here. Private staging pending independent qualification.
