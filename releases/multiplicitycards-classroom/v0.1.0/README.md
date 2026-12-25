# StackWeft MultiplicityCards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Offline elementary invented symbol-card arithmetic: count how many of A,B,C,D occur in an authored row, then distinguish occupied kinds, singleton cards, repeated kinds, all cards participating in repeated kinds and copies beyond the first. These are different exact numbers, useful for teaching frequency tables. Unlike CoverTiles' two-set membership, this examines multiplicity in a single authored ordered row. The original DataCheck duplicate-participation arithmetic is used only for fictional classroom cards, not record quality/enforcement, deduplication, identity, data filtering or policy decisions.

## Use
Python 3.9+ standard library. Extract:
```
python -B multiplicitycards.py build EXAMPLE.json lesson.zip
python -B multiplicitycards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh .zip output only; existing files unchanged. Verify recreates all bytes from independently held source and supplied SHA256. Same Python/ZIP implementation recommended. No accounts/network.

## Authoring
Strict UTF-8 JSON <=64 KiB, exact fields schema stackweft.multiplicitycards.lesson.v1, title printable trimmed1–120, cases1–32. Each case unique ASCII lowercase id (starts letter, then letters/digits/hyphens,1–32) and cards list0–12 strings each exactly A, B, C or D. No actual records, real names, duplicate/extra fields or other values. Example:
```json
{"schema":"stackweft.multiplicitycards.lesson.v1","title":"Invented cards","cases":[{"id":"x","cards":["A","B","A","C"]}]}
```

## Outputs and method
Native Counter arithmetic counts symbol multiplicities, and sums all members of kinds with count greater than one. Occupied kinds = number of nonzero kinds. Singleton cards = count of kinds with one card. Repeated kinds = count of kinds with at least two. Repeated membership = total number of cards in those repeated kinds; extra copies beyond first = total cards minus occupied kinds. Verify repeated membership = total minus singletons, extras = repeated membership minus number repeated kinds. The example A,B,A,C has counts2,1,1,0; occupied3, singles2, repeated kinds1, repeated membership2, extras1. Empty row yields all zeros. No cards are removed or selected.
Packet lesson.json exact source, report.json, worksheet.txt (unanswered plain literal text), answer-key.txt separate, manifest.json four payload hashes. Report schema, title, credit, source_sha256, native_fragment_sha256, ordered cases. Each row id, card_count, counts dictionary A-D, occupied_kinds, singleton_cards, repeated_kinds, repeated_membership_cards, extra_copies_beyond_first. All counts exact integers. No actual document/registry use, dataset deduplication or validation claim.

Regular local source/packet only, no symlink. Shared8 MiB limit before writing. Exit0 success, exit2 malformed/mismatch. Retain source, packet and printed digest.

## Qualification and provenance
`python -OB -m unittest -v test_multiplicitycards`: 5 tests including all 5,461 A-D rows length0–6 with independent literal pair membership and count witnesses, sample, answer separation, malformed and actual CLI replay. Original single arithmetic expression retained verbatim; complete parent source only linked. Exact original/canonical LicenseRef-NULLIFY-Attribution-1.0 retained with creator credit. See PROVENANCE.
