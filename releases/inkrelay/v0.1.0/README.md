# InkRelay v0.1.0

InkRelay turns saved stylus traces of individual lowercase English letters into text a person can copy or correct. It shows each suggested letter, two alternatives, and a review cue when the top choices are close. Use it to try a small assistive reading workflow on recorded strokes, not to transcribe a photograph, words written in one continuous trace, or unrestricted handwriting.

```sh
python inkrelay.py read verified-run/example.json
python -m unittest discover -v
``

Run from the extracted ZIP with Python 3.10+. Each sample JSON object has an `id` plus `strokes`, a list of pen-down strokes; each stroke is an ordered list of `[x, y]` points. Supply one isolated glyph per sample in reading order. The output `lowercase_preview` uses `[?]` for close-score suggestions. A cue is an approximation, not a correctness guarantee. The included three real source examples are labeled i, n, k upstream; this release suggests i, u, f, showing why an operator should review the proposed text. The program never infers the writer's identity.

[Model card](MODEL-CARD.md) · [Data and exact training](PROVENANCE.md) · [Citation](CITATION.cff)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft SW-28-01 Assistive reading and captioning.
