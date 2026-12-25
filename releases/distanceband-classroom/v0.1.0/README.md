# StackWeft DistanceBand Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Offline elementary invented dyadic number-line arithmetic. Given a center, nonnegative radius and probe, learners calculate two endpoints, exact signed displacement and absolute distance, decide inside/boundary/outside, and recognize closed-band inclusion. This is a purely classroom arithmetic subset from original SuiteMill's numeric absolute-distance/inclusive comparison expression. It is not a model evaluation, actual tolerance standard, operational test gate, quality decision, physical measurement or test management platform parity. Distinct from SuiteMill Studio's campaign comparisons and BandEquation's multirow substitutions.

## Start
Python 3.9+ standard library. Extract:
```
python -B distanceband.py build EXAMPLE.json lesson.zip
python -B distanceband.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only; no overwrite. Verify reconstructs all packet bytes from independent source and supplied SHA256. Use same Python/ZIP implementation for byte replay.

## Inputs
Strict UTF-8 JSON <=64 KiB; exact schema stackweft.distanceband.lesson.v1, printable trimmed title1–120, cards list1–32. Each card unique ASCII lowercase id (letter then letters/digits/hyphens,1–32), center and probe integers or quoted signed fractions (numerator 1–2 digits, denominator 1,2,4,8) with magnitude <=20, radius same dyadic form 0–8. No booleans, floats, duplicate/extra fields. Only invented numbers.
```json
{"schema":"stackweft.distanceband.lesson.v1","title":"Invented number cards","cards":[{"id":"x","center":"-3/2","radius":"3/4","probe":"-9/4"}]}
```

## Method and report
Lower=center−radius, upper=center+radius. Signed displacement=probe−center, distance=absolute value. The original pure SuiteMill expression computes round(abs(p−a),12) and compares inclusively; on our bounded dyadic Fractions results are exact (denominators≤8). Compare with exact closed endpoint inequality. Distance < radius means inside, equal means boundary, greater outside. Radius0 only center is a boundary member. Example above endpoints−9/4 and−3/4, displacement−3/4, distance3/4, boundary and inclusive true. No pass/fail policy or candidate selection.
Packet lesson.json exact source, report.json, worksheet.txt blank prompt, separate answer-key.txt, manifest.json four hashes. Report schema, title, credit, source_sha256, native_fragment_sha256 and cards. Row id; center/radius/probe/lower/upper/signed_displacement/distance (exact rational strings), classification inside/boundary/outside, inclusive Boolean. Literal plaintext and JSON only. No operational tests, model, actual data, rendering or network.

Regular local source/verify files, no symlink. Shared8 MiB before writing. Exit0 success, exit2 invalid/mismatch. Retain source, output and printed pin.

## Qualification/rights
`python -OB -m unittest -v test_distanceband`: five tests including 2,601 independently scaled integer endpoint/distance cases, exact parent arithmetic fragment and report, plaintext sample, malformed inputs and actual CLI replay/cap. Original MIT/NOTICE and canonical attribution preserved. Full original source referenced only, no model/training/actual laboratory data or broader parent gate included.
