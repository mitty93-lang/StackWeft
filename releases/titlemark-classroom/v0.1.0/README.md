# StackWeft TitleMark Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Offline invented line-card worksheet about how marked title candidates and fallback lines differ in a simple document notation rule. Teachers author short lists of fictional line cards; learners find candidate positions and which rule selects a title. Exact original GalleryRoute title function checks the classroom answer without any document parser, real files, gallery routing, model or corpus. Unlike GalleryRoute DocStudio's link closure and OutlineCraft HTML heading hierarchy, this teaches a particular literal line ordering and marker convention only, not a document rendering or standards claim.

## Start
Python 3.9+ standard library. Extract locally:
```
python -B titlemark.py build EXAMPLE.json lesson.zip
python -B titlemark.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP output only; no overwrite. Verify rebuilds from exact source, compares all packet bytes and supplied pin. Same Python/ZIP implementation recommended.

## Input
Strict UTF-8 JSON <=64 KiB, schema stackweft.titlemark.lesson.v1, printable trimmed title1–120, cards list1–32. Each card unique lowercase ASCII id (starts letter then letters/digits/hyphens,1–32 chars), lines list1–12 strings each printable and up to64 characters, empty allowed. No embedded line separators or actual documents, extra/duplicate fields. Example:
```json
{"schema":"stackweft.titlemark.lesson.v1","title":"Invented title cards","cards":[{"id":"x","lines":["First line","A heading","=-="]}]}
```

## Rule and report
Trim each authored line. A marked candidate is any nonempty line not beginning dot or colon, followed immediately by at least three characters, each equals or hyphen. First marked candidate wins; otherwise first nonempty line not beginning dot/colon/equals is fallback. If neither present, no title. Native exact GalleryRoute title function checks selected text; report also includes every potential marked line position, fallback position even when a mark wins, actual chosen line and reason. Example line2 wins for mixed marker =-=; fallback line1 would otherwise win. This is original tool-specific notation only, no general Markdown/ReST parser or quality judgment.
Packet contains lesson.json exact source, report.json, worksheet.txt (unanswered), separate answer-key.txt, manifest.json four payload hashes. Report schema, title, credit, source_sha256; cards ordered rows id, marked_candidates 1-based list, fallback_candidate int/null, selected_line int/null, selected_text string (empty if none), reason marked/fallback/none. Plain literal text and JSON, no active HTML/Markdown, URLs are not opened or rendered as authored markup.

Regular local input/verify files, reject symlinks. Shared8 MiB packet cap before write. Exit0 success, exit2 malformed/mismatch. Retain original source and packet with printed pin. No actual documents, external fetch, automation/model/training, route recommendations or security use.

## Qualification and rights
`python -OB -m unittest -v test_titlemark`: 512 independent literal three-line cases, original exact title-function pin, sample and inert markup, invalid envelopes, actual CLI replay and cap. Exact MIT/NOTICE/historical provenance/canonical attribution retained; complete original source linked only, no archive/model or actual corpus.
