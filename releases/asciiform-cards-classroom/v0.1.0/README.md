# AsciiForm Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Offline fictional fixed Unicode codepoint worksheet. Inspect each of nine invented whole symbols, casefold sequence, NFKD decomposition, then count decomposed positions that are kept or omitted by a purely ASCII projection. Learn why this transform loses literal information. Original ShelfThread supplies only the isolated ordinary expression, StackWeft SW-16-04 Personal knowledge management historical lineage. Distinct from OrderForms' stable NFKC sorting and NormalizationCards' NFC equality: this enumerates one symbol's decomposed codepoints and counts discarded points without any identity or equivalence matching. No actual notes, tags, identities, source strings beyond listed symbols, security/spoof analysis, transliteration service, search, model or network.
## Start
Python 3.10+ standard library; local extraction:
```
python -B asciiformcards.py build EXAMPLE.json lesson.zip
python -B asciiformcards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only; no overwrite. Verify reconstructs packet using independent original lesson and expected digest. Same runtime/Unicode/ZIP recommended. Regular local files only; no symlink; shared8 MiB limit before output. Exit0 success,2 invalid/mismatch.
## Input
Strict UTF-8 JSON <=64 KiB. Schema stackweft.asciiformcards.lesson.v1; printable trimmed title1–120; cards1–32. Unique ASCII id starts lowercase letter then letters/digits/hyphens1–32. Marks list0–12 of exactly nine fixed whole symbols A,a,é,e with combining acute,ﬁ,²,①,Ω,🟠. No arbitrary combinations; repeats/empty allowed. Unknown/duplicate fields rejected.
```json
{"schema":"stackweft.asciiformcards.lesson.v1","title":"Invented codepoints","cards":[{"id":"x","marks":["\u00e9","\ufb01","\u03a9"]}]}
```
Casefold then NFKD compatibility decomposition. Kept positions are those with codepoint below128, dropped are all others. Positions one-based within decomposed sequence, not raw. Example é raw U+00E9, folded U+00E9, decomposed U+0065/U+0301, kept[1], dropped[2], ASCII e length1, dropped1. Ligature ﬁ casefolds to f/i, both kept. Ω folds to lowercase omega U+03C9, dropped[1], no ASCII result. These transformations are observations of the fixed symbols, not a general language conversion or security function. JSON string depiction in literal output preserves code points.
Packet lesson.json exact source, report.json, worksheet.txt unanswered literal, separate answer-key.txt, manifest.json hashes. Report schema/title/credit/source_sha256/native_fragment_sha256/cards; each id,marks (mark,raw_codepoints,folded_codepoints,decomposed_codepoints,kept_positions,dropped_positions,ascii_text,ascii_length,dropped_count),total_ascii,total_dropped. 
## Qualification
Five optimized tests,820 independent explicit fixed mapping references across all rows length0–3, native original expression cross-check, actual CLI/invalids. Exact original MIT and historical NOTICE/canonical attribution, no original model/records/source corpus or complete parent. Private only.
