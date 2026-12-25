# StackWeft LogicCards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Offline invented Boolean classroom exercise: compare conjunction and disjunction truth tables, inspect expanded conjunction branches and demonstrate equivalence, absorption and precedence. This uses the exact pure expression-parser sections from StackWeft LicenseWeft, without real licensing metadata, policy approvals, legal determination or package evaluation. Distinct from prior CoverTiles finite set coordinates, ConcordanceCards lexical positions and PaperIndex authored bibliography.

## Use
Python 3.9+ standard library; no network or external input. Extract locally and run:
```
python -B logiccards.py build EXAMPLE.json my-lesson.zip
python -B logiccards.py verify EXAMPLE.json my-lesson.zip <printed-sha256>
```
Build requires a fresh local ZIP filename; no overwrite. Verify reconstructs exact packet bytes from supplied original input and checks expected SHA-256. Use same Python/ZIP implementation for archival byte replay.

## Schema
UTF-8 JSON up to 64 KiB. Exact fields schema=stackweft.logiccards.lesson.v1, title printable 1–120 characters, cases list 1–24. Each case requires unique lowercase ASCII id (letter then letters/digits/hyphens, 1–32 chars), ordered list symbols of 1–4 distinct uppercase A/B/C/D, and left/right expressions of 1–120 characters and at most 40 tokens. Allowed tokens are declared symbols, AND, OR and parentheses; spaces accepted. AND binds more tightly than OR. No negation, arithmetic, code, actual license names, WITH or external references. No duplicate or extra fields.
```json
{"schema":"stackweft.logiccards.lesson.v1","title":"Invented logic cards","cases":[{"id":"absorb","symbols":["B","A"],"left":"A OR (A AND B)","right":"A"}]}
```

## Reports
Packet contains lesson.json (exact original), report.json, worksheet.txt (answer-free), answer-key.txt (teacher), manifest.json (four payload SHA-256 hashes). In report, source_sha256 binds exact input. Each case has id, original symbol order, original left/right strings, expanded left_branches/right_branches (conjunction sets; not necessarily minimized), table (all ordered 0/1 assignments, with corresponding left/right value), equivalent (all rows equal). Example absorption gives branches [A] and [A,B] versus [A], both truth tables agreeing. The separate worksheet provides assignments but no result bits. Teacher key contains native branches and exact rows. Plain .txt outputs intentionally do not render user markup.

No real-world rights decisions, models, agents, security rules, applied optimization, real records, teaching identifiers or network. Regular local inputs only; no symlinks. Shared 8 MiB ceiling for build and verify before output creation. Exit 0 success, 2 invalid/mismatch. Keep exact source, packet and pin together.

## Provenance/testing
`python -OB -m unittest -v test_logiccards` checks original lexical parser fragment pin and AST inventory, 3,072 independent direct truth witnesses, exact native example/replay, strict invalid controls and bounds. See PROVENANCE and TEST-RESULTS. MIT original pure parser fragment, notice and canonical custom credit grant retained; full source referenced only by canonical link and exact digest.
