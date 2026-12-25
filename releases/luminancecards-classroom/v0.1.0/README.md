# StackWeft LuminanceCards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Offline invented color-number arithmetic cards. For two authored six-digit sRGB values, decode the three channel integers, compare simple raw channel mean, and compare modeled relative luminance displayed to 12 decimal places. Equal channel means can have different luminance. This is a classroom visual-assistance mathematics subset from exact PaletteAssist color arithmetic, without rendered images, contrast decisions, accessibility certification, adjustment search, or actual display data. Unlike CoverTiles finite memberships, GrayStep grid rounding, or ContrastWeave token threshold review, this teaches why the two scalar color arithmetic measures differ.

## Start
Python 3.9+ standard library, no network. Extract locally:
```
python -B luminancecards.py build EXAMPLE.json lesson.zip
python -B luminancecards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh output path required, no overwrite. Verify regenerates and checks all bytes from original input, with expected SHA256. Same Python/ZIP implementation recommended for archival replay.

## Input
UTF-8 JSON 64 KiB limit, no duplicate/extra fields. Schema stackweft.luminancecards.lesson.v1, printable trimmed title 1–120 characters, 1–32 pairs. Each pair id unique lowercase ASCII letter then letters/digits/hyphens 1–32 chars, left/right six-digit hex strings beginning #. Case retained. Only authored numbers; no actual images, color sampling, external files/operations.
```json
{"schema":"stackweft.luminancecards.lesson.v1","title":"Invented pairs","pairs":[{"id":"red-green","left":"#FF0000","right":"#00FF00"}]}
```

## Arithmetic and report
Native exact source fragment decodes RGB and computes sRGB relative luminance using channel c=x/255, linear function c/12.92 when c<=0.04045, else ((c+0.055)/1.055)^2.4, weighted sum coefficients 0.2126,0.7152,0.0722. Raw arithmetic channel mean is exact rational (R+G+B)/3 in integer channel units. Luminance uses original binary float formula, displayed as decimal to twelve places; relation compares the displayed twelve-place values exactly as rational decimal strings. It does not assert equality at unrounded precision. Example red/green each mean85; luminance0.212600000000 vs0.715200000000, so mean equal and luminance left less.
Packet entries exact lesson.json, report.json, plain worksheet.txt (unanswered), answer-key.txt, manifest.json (four payload digests). Report fields schema, title, creator, source_sha256, ordered rows pairs. Each pair id, left/right card (hex, rgb list, channel_mean rational, luminance_12dp decimal), channel_mean_relation and luminance_12dp_relation (less/equal/greater, comparing left with right). Keep learner worksheet separate from teacher key.

No model, user tracking, actual display representation, real person data, physical measurement, hardware or optimization. Regular local inputs only, no symlink verification files. Shared 8 MiB packet cap before writing. Exit0 success, exit2 invalid/mismatch. Store original lesson, output and printed pin together.

## Original rights and qualification
`python -OB -m unittest -v test_luminancecards`: exact native two-section source pins, 512 Decimal high-precision reference values including both sides of transfer threshold and exact rational means, actual CLI replay, invalid controls and literal worksheet. Original source/rights provenance linked in PROVENANCE. Only native rgb/luminance pure fragment retained, no original repair or audit workflow.
