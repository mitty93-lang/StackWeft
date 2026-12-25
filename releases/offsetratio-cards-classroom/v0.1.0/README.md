# OffsetRatio Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

A complete offline fictional fraction worksheet about adding the same positive constant to the numerator and denominator of a ratio. Compare plain and shifted ratios, compute their exact difference, investigate equal values and the zero denominator case. Original PaletteAssist supplies only its ordinary fixed-offset arithmetic expression, as StackWeft SW-28-03 educational subset. Unlike LuminanceCards' color-transfer arithmetic and RatioOrder's general ordering, this compares the same invented pair before and after a fixed positive offset; no palette, contrast rule, design recommendation, conformance, actual display, physical measurements, control, optimization or real data.

## Start
Python 3.10+ standard library, local extraction:
```
python -B offsetratiocards.py build EXAMPLE.json lesson.zip
python -B offsetratiocards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only; no overwrite. Verify reconstructs packet bytes from original input and verifies expected pin; same Python/ZIP implementation recommended. Regular local files only, no symlink. Shared8 MiB packet cap checked before output. Exit0 success,2 malformed/mismatch. Retain original input and printed pin separately.

## Input
Strict UTF-8 JSON <=64 KiB. Schema stackweft.offsetratiocards.lesson.v1; printable trimmed title1–120; cards1–32. Each unique lowercase ASCII id begins letter, then letters/digits/hyphens1–32; pairs list1–12, each exactly two integers0–20. Each integer denotes an invented fraction with denominator20. Unknown/duplicate fields, bool, floats or real measurement rejected.
```json
{"schema":"stackweft.offsetratiocards.lesson.v1","title":"Invented ratios","cards":[{"id":"x","pairs":[[2,6],[0,20],[0,0]]}]}
```
Let l=min(a,b), h=max(a,b). Plain ratio h/l if l>0, undefined otherwise. Shifted ratio (h+1)/(l+1) because original fraction pair is l/20,h/20 and offset 1/20. Exact difference for l>0 is (h−l)/(l(l+1)); shifted minus one equals (h−l)/(l+1). Example 2,6: plain3 shifted7/3 difference2/3 shifted−1=4/3. 0,20: plain undefined shifted21. 0,0: plain undefined shifted1. Equal positive pair gives both1. Results use exact rational arithmetic, with separate execution of original floating-point expression checked within relative/absolute 1e−12 on each allowed input. No rounding choice or recommendations.

Packet lesson.json exact source, report.json, worksheet.txt unanswered literal, separate answer-key.txt and manifest.json four hashes. Report schema,title,credit,source_sha256,native_fragment_sha256,cards. Each card id,pairs; per pair first,second original integer tokens, lower,upper rational values, plain_ratio/null, offset_ratio, plain_minus_offset/null, offset_minus_one. Exact ratios as reduced fraction strings.

## Qualification and provenance
Five optimized tests including all 441 independent integer algebra references across the entire permitted pair grid, native expression cross-check and actual CLI replay/malformed controls. Historical PaletteAssist source exact pure ratio fragment, original MIT/NOTICE and canonical attribution grant retained. No original optimizer, physical color values, thresholds, source fixtures or full parent included. Private staging pending independent review.
