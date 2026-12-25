# ClampPair Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

A complete offline invented-number worksheet exploring the fixed function C(n)=min(100,max(0,n)). Learn repeated application, signed adjustments, narrowed absolute gaps and equality created by clamping. Unlike DistanceBand (classify without replacement), RoundBand (rounding), DeltaBalance (two supplied arithmetic differences), and interval-bound workshops (range enclosure), this uses two independently authored integers and performs a fixed elementary min/max replacement, then compares the pair. No real data, models, prediction, optimization, control, physical quantity, or operational application.

## Start
Python 3.10+ standard library. Extract locally:
```
python -B clamppair.py build EXAMPLE.json lesson.zip
python -B clamppair.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only, no overwrite; exact replay uses separately retained original and expected pin. Same runtime/ZIP implementation recommended. Regular local files, no symlink, shared8 MiB packet limit before writing. Exit0 success,2 malformed/mismatch.

## Input
Strict UTF-8 JSON <=64 KiB, schema stackweft.clamppair.lesson.v1; printable trimmed title1–120; cards1–32. Unique lowercase ASCII id1–32 begins letter then letters/digits/hyphens. First and second exact integers -20..120. Extra/duplicate fields, booleans, floats, nonfinite values and out-of-range integers rejected.
```json
{"schema":"stackweft.clamppair.lesson.v1","title":"Invented pair","cards":[{"id":"x","first":-7,"second":112}]}
```
C(n)=0 below zero, C(n)=n for 0≤n≤100, C(n)=100 above100. Endpoints count as inside. Signed adjustment C(n)-n; absolute magnitude |C(n)-n|; second clamp C(C(n))=C(n). Before signed difference b-a, after C(b)-C(a), before absolute gap |b-a| and after |C(b)-C(a)|. Gap reduction is original minus new, nonnegative. Equality after may occur for unequal original values. Example -7,112 ->0,100, adjustments+7 and -12, original gap119, new100, reduction19. Example -9,-2 both become0 despite original gap7. No order reversal; a descending input gives nonpositive signed difference before/after. The numbers carry no real measurement/units or performance interpretation.

Packet includes exact lesson.json, report.json, unanswered literal worksheet.txt, separate answer-key.txt and manifest.json four hashes. Report schema/title/credit/source_sha256/native_fragment_sha256/cards. Each card id,first,second (term objects), original_signed_difference,clamped_signed_difference,original_gap,clamped_gap,gap_reduction (integers), same_after_clamp,originally_equal (booleans). Term object value,clamped,signed_adjustment,adjustment_magnitude,second_clamp (integers), region (below/inside/above).

## Qualification and origin
Five native tests with assertions enabled, all19,881 independent nearest-integer finite references covering all input pairs, actual CLI replay, malformed/size/wrong-pin/no-overwrite. Historical ReportWeft supplies only the exact elementary min/max expression. Original MIT, exact historical rights/creator excerpt and canonical grant retained. No World Bank data, original forecast/fitting, network or parent/fixtures. See PROVENANCE.md.
