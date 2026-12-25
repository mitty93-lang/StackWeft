# StackWeft TokenPattern Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Offline invented line-card exercise for literal token shapes and the original GalleryRoute fixed lexical filters. Learners list token-shaped spans, identify fixed omitted words/prefixes or a marked line, and tally retained/omitted tokens. This teaches a specific finite lexical rule, not language understanding, model training, actual documentation processing, routing, or corpus analysis. Unlike TitleMark's heading selection and ConcordanceCards' authored queries, this examines token shape and fixed exclusion reasons.

## Start
Python 3.9+ standard library. Extract:
```
python -B tokenpattern.py build EXAMPLE.json lesson.zip
python -B tokenpattern.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP output only, no overwrite. Verify independently rebuilds packet from original source and expected pin. Same Python/ZIP implementation recommended. No accounts/network.

## Input
Strict UTF-8 JSON <=64 KiB. Schema stackweft.tokenpattern.lesson.v1, title printable trimmed1–120, cards list1–32. Each card unique lowercase ASCII id (letter then letters/digits/hyphens 1–32) and line printable ASCII0–64 characters, no colon or slash, no embedded newline. Empty line accepted. Invented cards only, no actual documents or URLs.
```json
{"schema":"stackweft.tokenpattern.lesson.v1","title":"Invented token cards","cards":[{"id":"x","line":"The MAPLE and plot_seed, x12 blue."}]}
```

## Method
ASCII case folding; recognize spans beginning a-z with 2–29 following letters/digits/underscores (total 3–30 characters), using left-to-right nonoverlapping search. Punctuation and short fragments are outside this token shape (not classed as omitted tokens). A line whose trimmed-left text begins double-dot and space omits every found token. Otherwise exact fixed words listed below and tokens beginning plot_ are omitted. Native GalleryRoute clean function checks retained list. No URL handling or actual document imports exposed; no model or policy.
Fixed words: that this with from using which these their have learn scikit example shows given demonstrate used when than will what your with more can see data also such they are the and for our one not each.
Example yields maple, x12, blue as retained; the and and fixed-word, plot_seed fixed-prefix. Positions are 1-based inclusive in the authored ASCII line, preserving exact spacing. This is tool-specific lexical shape, not general linguistic tokenization.

## Report and verification
Packet lesson.json exact source, report.json, worksheet.txt unanswered, separate answer-key.txt, manifest.json four payload hashes. Report schema/title/credit/source_sha256, cards (id, line_omitted Boolean, tokens [{token,start,end,reason}], retained list, retained_count, omitted_count). Reasons line-marker/fixed-word/fixed-prefix/retained. Plain literal text/JSON only. Regular local input/verify files only, no symlink, shared8 MiB cap before output creation. Exit0 success, exit2 malformed/mismatch. Retain source, packet and printed pin. No network, actual data, model/training/routing or conformance claims.

## Qualification and provenance
`python -OB -m unittest -v test_tokenpattern`: five optimized tests, 126 independent direct lexical scanner cases (including 30-character cap and line marker), exact source fragment pins, sample and malformed input, actual CLI replay/cap. Exact original MIT/NOTICE/historical provenance and canonical attribution preserved; full parent source linked only, no model/data/archive.
