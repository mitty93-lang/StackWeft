# Millionth Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

A complete fictional offline decimal fraction arithmetic worksheet. Multiply an authored decimal by one million exactly, distinguish integral millionths and fractional millionths, compute bounding integers and convert both bounds back to exact rational values. No chosen rounding, model quantization, optimization, feature/tensor arithmetic, actual measurements, CPU execution/runtime claim or deployment. StackWeft SW-01-04 CPU runtimes lineage from IntegerLoom v0.1.0, purely its original scaling constant and elementary multiplication. Distinct from RatioOrder comparisons and UnitReconcile physical-unit conversions: this is exact decimal place-value reasoning with signed floor/ceiling witnesses.

## Start
Python 3.10+ standard library, local extraction:
```
python -B millionthcards.py build EXAMPLE.json lesson.zip
python -B millionthcards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh local ZIP only; no overwrite. Verify compares rebuilt bytes using retained original source and expected checksum. Same Python/ZIP implementation recommended. Regular local files only, no symlink. Shared 8 MiB cap checked before writing. Exit0 success,2 invalid/mismatch. Retain source and printed pin separately.
## Input
Strict UTF-8 JSON <=64 KiB. Schema stackweft.millionthcards.lesson.v1; printable trimmed title1–120; cards1–32. Unique id lowercase ASCII starts letter then letters/digits/hyphens,1–32. Decimals list1–12, strings representing decimal values between −12 and12 inclusive, optional negative sign, no leading zeros except zero, 1–8 fraction digits if decimal point used. No exponent, plus sign, actual measurement, JSON numeric token, whitespace, unknown/duplicate fields. Trailing zeros and negative zero permitted.
```json
{"schema":"stackweft.millionthcards.lesson.v1","title":"Invented fractions","cards":[{"id":"x","decimals":["1.234567","1.23456789","-0.00000001"]}]}
```
## Exact arithmetic
Scaled value z = number ×1,000,000. Integral if denominator of reduced z equals1. Lower q=floor(z), upper ceil(z). Original number is bounded by q/1,000,000 and ceil(z)/1,000,000. Distance above lower integer = z−q, from0 inclusive through strictly below1. For 1.234567 scaled exactly1234567 so both bounds equal and distance0. For 1.23456789 scaled123456789/100, bounds1234567 and1234568, distance89/100. For −0.00000001 scaled−1/100, bounds−1 and0, distance99/100. These are exact signed arithmetic, not rounding decisions. No model or measured data.

Packet lesson.json exact source, report.json, worksheet.txt unanswered literal, answer-key.txt separate and manifest.json four hashes. Report schema/title/credit/source_sha256/native_fragment_sha256 (two pinned files)/cards. Per decimal: decimal original string, exact reduced fraction, scaled_exact reduced fraction, is_integral, scaled_integer or null, lower_integer and upper_integer, lower_value and upper_value rational original-scale bounds, fraction_above_lower rational scaled distance. Exact integers/string fractions.

## Qualification and provenance
Five optimized native tests, 1,600 independent digit-integer/fraction and quotient/remainder references, example incl negative and trailing-zero forms, actual CLI replay, malformed inputs. Original IntegerLoom MIT and historical NOTICE with canonical credit/provenance, no original Wine data/model/weights or implementation. Private staging pending independent QA.
