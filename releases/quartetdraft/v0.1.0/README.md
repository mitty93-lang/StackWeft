# QuartetDraft v0.1.0

QuartetDraft writes an editable MIDI melody from a few starting notes. Use it to explore a short first-violin variation, compare likely next pitches, or create an exercise for a notation editor. The model learns pitch intervals from historical string-quartet scores. It runs offline using Python 3.10+ standard library, with no account, GPU or external service.

```sh
python quartetdraft.py suggest verified-run/example.json
python quartetdraft.py render verified-run/example.json draft.mid
python -m unittest discover -v
```

Open `draft.mid` in a MIDI-capable sequencer or notation editor. The example starts from four pitches in a documented public-domain score. Copy the request to set `seed_pitches` (2–12 MIDI pitches 55–91 with leaps at most an octave), `notes` (1–128 additional notes), `bpm` (40–220), and `random_seed` (unsigned 32-bit integer). The renderer refuses to overwrite an existing file.

Each note has uniform eighth-note timing, one violin voice, no accompaniment and no audio rendering. The frozen composer-disjoint benchmark covers historic printed music; it measures next-interval probabilities rather than listening quality. [Model card](MODEL-CARD.md) · [Full trained counts](verified-run/weights.json) · [Source and replay](PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code and trained counts MIT; score sources OpenScore CC0 1.0.
