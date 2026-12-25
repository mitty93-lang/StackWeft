# JsonLength Cards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Offline fictional two-string JSON representation arithmetic worksheet. Compare raw characters and UTF-8 bytes of two authored short symbol strings, then compare their complete fixed-structure JSON representation with Unicode preserved versus ASCII-escaped. Learners count structural punctuation, indentation, escapes and terminal line feed. Original ContextParcel supplies only its pure serialization function, as StackWeft SW-11-06 Context assembly educational subset. Distinct from FoldText line wrapping, NormalizationCards canonical composition and SpacingCards whitespace collapse; this lesson counts exact representation overhead without source alteration. No actual data, model, assembly/limit decisions, network, external files, extraction or dynamic execution.
## Start
Python 3.10+ standard library, extracted locally:
```
python -B jsonlengthcards.py build EXAMPLE.json lesson.zip
python -B jsonlengthcards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only, no overwrite. Verify compares rebuilt packet bytes from the independently retained source and printed digest. Same Python/ZIP implementation recommended. Regular local files only, no symlink; shared8 MiB packet cap checked before output. Exit0 success,2 malformed/mismatch.
## Input
Strict UTF-8 JSON <=64 KiB. Schema stackweft.jsonlengthcards.lesson.v1; printable trimmed title1–120. Cards1–32, unique lowercase ASCII id starts letter followed by lowercase letters/digits/hyphens1–32. Each a,b string0–12 characters solely A,B,é,Ω,🟠, space, double quote, backslash, LF/tab. Unknown/duplicate fields, arbitrary strings or surrogate fragments rejected. These are fixed fictional symbols only. 
```json
{"schema":"stackweft.jsonlengthcards.lesson.v1","title":"Invented JSON","cards":[{"id":"x","a":"éΩ","b":"🟠"}]}
```
## Exact method
Make a fixed object with keys a and b, output sorted a before b, indent two spaces, one space after colon, comma after first value, terminal LF. Both forms escape quote/backslash/tab/LF; native leaves non-ASCII encoded as UTF-8, alternate ASCII renders Unicode escapes (🟠 as surrogate-pair notation). For empty strings the complete representation has25 ASCII characters/bytes. Example éΩ and 🟠, raw3 characters and8 UTF-8 bytes, native28 characters/33 bytes, ASCII49 bytes, difference16. For a raw string A quote backslash, b LF tab, raw5 chars/bytes, both complete forms34 bytes, difference0. All output is literal plain text or nested JSON string depiction, not rendered or executed.
Packet lesson.json exact source, report.json, worksheet.txt unanswered literal, separate answer-key.txt, manifest.json four hashes. Report schema/title/credit/source_sha256/native_fragment_sha256/cards; card id,a,b,raw_characters,raw_utf8_bytes,native_literal,native_characters,native_utf8_bytes,ascii_literal,ascii_bytes,ascii_minus_native_bytes. UTF-8 bytes count encoded representation, not nested report JSON.
## Qualification and provenance
Five optimized tests, 1,221 independent manually constructed JSON layout/escape cases, actual CLI replay and malformed guards. Exact original ContextParcel pure function, MIT and historical NOTICE preserved with canonical attribution grant. Historical NOTICE retains prior dataset citation and commands for provenance only; no actual data, old pipeline, model or original implementation included or run. Private staging pending review.
