# StackWeft ParallelOrder Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Offline invented classroom document comparison: two authored editions contain identical row IDs, each row containing six fictional text panels A–F. Match by ID rather than position, calculate original/revised ordinal placement, and mark exact changed panels separately from moved rows. Learners complete the literal worksheet; teachers retain a separate key and reproducible packet. This is a structural alignment teaching exercise derived from ParallelProof's pinned segment method, not translation or linguistic quality, no model or real corpus. Distinct from ConcordanceCards token queries and PaperIndex explicitly assigned bibliography topics; no language metadata or translation decision.

## Use
Python 3.9+ standard library. Extract locally:
```
python -B parallelorder.py build EXAMPLE.json lesson.zip
python -B parallelorder.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP output required. Verify rebuilds from exact independent source and compares every packet byte and expected checksum. Same Python/ZIP implementation recommended. No accounts, network or external operations.

## Input
Strict UTF-8 JSON up to64 KiB, no duplicate/extra fields. Schema stackweft.parallelorder.lesson.v1; printable trimmed title 1–120 chars; before and after ordered lists of 1–16 rows with identical unique integer IDs 1–99. Each row has id and panels (exactly six nonblank printable text strings 1–48 characters). Panel positions correspond to A,B,C,D,E,F. Text authored for fictional worksheets only, no names/actual documents/data. Example:
```json
{"schema":"stackweft.parallelorder.lesson.v1","title":"Invented panels","before":[{"id":9,"panels":["a","b","c","d","e","f"]}],"after":[{"id":9,"panels":["a","b","c","D","e","f"]}]}
```

## Results and method
Exact native ParallelProof audit creates per-row six positional segment digests. Fictional panels map internally in fixed order to the original six column slots; the slots are used only for structure, not treated as languages or translation. Compare independent row-ID ordinal indexes, and compare each native exact segment digest by row ID. Native canonical normalization validation is retained but digest uses original text, so case and spacing remain significant. No automatic alignment guessing/reordering. Packet entries lesson.json exact source, report.json, worksheet.txt, answer-key.txt, manifest.json four file hashes. Report schema, title, credit, source_sha256, same_order (boolean), same_text_by_id (boolean), rows (before-edition order). Row fields id, before_position and after_position (1-based), moved, changed_panels list of A–F. In above example, same_order true, same_text_by_id false, row9 position1 twice, moved false, changed D. Native example shows two moved rows and only B changed. Plain text worksheet/answer avoids rendering authored markup.

Input and packet must be regular local files, no symlinks. Shared8 MiB ceiling before output creation. Exit0 success, exit2 invalid/mismatch. Keep original lesson, packet and printed pin together. No actual records, media, model, training, translation, security, networking or provider effects.

## Qualification and rights
`python -OB -m unittest -v test_parallelorder` runs exact native pure-fragment validation, 384 independent permutation/mask cases (6,912 cell comparisons) and 1,152 row ordinal comparisons, sample, malformed controls and exact actual CLI replay. Exact original MIT/NOTICE and canonical attribution retained. Original complete source referenced but no corpus, model, training, archive extraction or other parent code redistributed. PROVENANCE has exact links and digests.
