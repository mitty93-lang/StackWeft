# EscapeCards Classroom v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Local fictional literal-character notation worksheet and separate answer key. Learn which punctuation characters are marked, where their positions are, how a prefix backslash changes each mark, and exact character length before and after. Reuses the single original pure ReportWeft report label escape function. StackWeft SW-16-03 Document authoring educational subset. Distinct from TokenPattern's token scanner and private FoldText's UTF-8 continuation/line boundaries. No actual document rendering, input sanitization guarantee, Markdown/HTML execution, personal or real records, data/model, network or external action.

## Start
Python 3.10+ standard library only, extract:
```
python -B escapecards.py build EXAMPLE.json lesson.zip
python -B escapecards.py verify EXAMPLE.json lesson.zip <printed-sha256>
```
Fresh ZIP only, no overwrite. Verification compares original source's rebuilt packet bytes and supplied pin; same Python/ZIP implementation recommended. Regular local input/packet files only, no symlink. Shared 8 MiB bound checked before writing. Retain source and pin separately. Exit0 success,2 invalid/mismatch.

## Inputs
Strict UTF-8 JSON <=64 KiB. Schema stackweft.escapecards.lesson.v1. Printable trimmed title1–120, cards list1–32. Each id unique lowercase ASCII starts letter then letters/digits/hyphens length1–32; notation has zero to40 characters from A B 0 1 2, space, period, comma, hyphen, backslash, vertical bar, star, underscore, square brackets, angle brackets, exclamation and hash. No unknown or duplicate fields, line/control characters, arbitrary text, actual URL or external data. Empty notation allowed.
```json
{"schema":"stackweft.escapecards.lesson.v1","title":"Invented marks","cards":[{"id":"x","notation":"A*B|0"}]}
```
## Rule and outputs
Mark backslash, vertical bar, star, underscore, square bracket, angle bracket, exclamation and hash; insert one backslash before each. Position is one-based in original, not output. Example notation A*B|0 marks positions 2,4, output literal A backslash star B backslash vertical-bar 0, length5→7, added2. Do not execute or render the result; worksheet and answer key use JSON string depiction. This is a notation transformation exercise, not a general rendering or security control.

Packet lesson.json exact source, report.json, worksheet.txt unanswered literal, answer-key.txt separate and manifest.json four hashes. Report fields schema,title,credit,source_sha256,native_fragment_sha256,cards; each card id,original,escaped,marked_positions,original_length,added_length,escaped_length. All lengths count ASCII characters, not encoded JSON bytes. The authored title remains literal plain text.

## Qualification and provenance
Five optimized tests, 838 independently enumerated marker and position witnesses, exact native CLI replay and malformed inputs. Original historical source MIT, exact NOTICE and canonical attribution grant preserved in the archive. Historical NOTICE is archival provenance only; its historical commands and source citations are not steps in this workflow. No historical source data, model, report or pipeline included. Private staging pending review.
