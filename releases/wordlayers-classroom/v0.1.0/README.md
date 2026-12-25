# StackWeft WordLayers Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Offline invented nested word-layer worksheet: an author explicitly marks each symbolic layer shown or hidden and places ordered text pieces and child layers. Learners compute both the all-text normalization and the shown-text result, including ancestor-hidden descendants, before comparing counts. This is an abstract document reading exercise based on the original AnchorAccess text method. No actual HTML, pages, controls, images, user data, real accessibility outcome, security or privacy mechanism. Distinct from LabelLink's readonly field label/hint association and GalleryRoute's document link closure.

## Start
Python 3.9+ standard library. Extract locally:
```
python -B wordlayers.py build EXAMPLE.json lesson.zip
python -B wordlayers.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP output only; no overwrite. Verify rebuilds from source and compares whole packet bytes and supplied expected SHA256. Same Python/ZIP implementation recommended.

## Authoring
Strict UTF-8 JSON up to64 KiB. Schema stackweft.wordlayers.lesson.v1, printable trimmed title1–120, cards list1–16. Each card has unique ASCII id (lowercase letter then letters/digits/hyphens,1–32) and layers object. Each layer has hidden Boolean and pieces list0–5 of printable string up to48 characters or another layer, maximum depth3 (root depth0). Empty string and empty layers allowed. No HTML rendering or evaluation; markup-like authored strings remain literal text.
```json
{"schema":"stackweft.wordlayers.lesson.v1","title":"Invented layers","cards":[{"id":"x","layers":{"hidden":false,"pieces":["sun",{"hidden":true,"pieces":["moon"]},"star"]}}]}
```

## Output and method
Original native text-node, cleaning and label-helper excerpt (exact source) operates over only constructed symbolic span nodes, no parser or HTML input. Native text joins pieces in authored order and collapses whitespace. All-text mode includes every layer regardless of flags; shown-text mode omits a hidden ancestor and its entire subtree; no actual hiding/access restriction. Count words by whitespace splits. Example gives all text "sun moon star" (3), shown text "sun star" (2). Packet lesson.json exact source, report.json, worksheet.txt unanswered, separate answer-key.txt, manifest.json four payload hashes. Report schema stackweft.wordlayers.report.v1, title, credit, source_sha256 and ordered cards (id, all_text, visible_text, all_word_count, visible_word_count, same_text). Output literal text/JSON, no active documents or network.

Regular local input/verify files, no symlinks. Shared8 MiB packet cap before writing. Exit0 success, exit2 malformed/mismatch. Keep original lesson, packet and printed pin. This does not implement browser visibility/accessibility, label policy, privacy filtering, actual record processing or model inference.

## Qualification and rights
`python -OB -m unittest -v test_wordlayers`: five native tests, 128 independent ancestor-mask and whitespace cases with both views, exact excerpt pin/AST inventory, literal example and markup strings, invalid input and actual CLI exact replay. Original MIT, historical provenance and canonical attribution preserved. Complete parent source linked only; no HTML parser/audit or third-party source pages included.
