# QuartetDraft model card

**What it creates:** one editable, range-bounded monophonic MIDI line after a short seed. Its only learned decisions are the next pitches; note lengths, playback tempo and velocity are fixed settings. It is designed for practice exercises and creating drafts, not for full quartets, style imitation, speech, or commercial audio production.

The probability model learns first-violin pitch intervals from 26 authentically transcribed historic works. It uses up to two preceding intervals, with count shrinkage toward shorter contexts and a smoothed unconditional fallback. We compare strengths on development composers only and refit on 18 works (six composers, 52,941 notes). We do not use test composers to choose the model or mix them into fitted counts. The holdout is eight works and 24,867 eligible target intervals from Brahms, Borodin and Dvořák.

| Fixed test recipe | Average bits per interval ↓ | Top-1 / 24,867 |
|---|---:|---:|
| Two-interval backoff | 3.49963040 | 7,043 |
| One-interval backoff | 3.65330599 | 4,892 |
| Unconditional counts | 3.86953728 | 3,904 |

Held-out intervals come from the published MXL files, using first violin voice 1, no repeat unfolding, ties continued only once, and no grace notes or secondary chord tones. Rests, flagged movement-ending bars and leaps greater than an octave break phrases; fewer than four retained pitches per phrase are not used. Benchmarked targets all have two preceding qualifying intervals. The accuracy and base-two log loss are about scored next intervals, not human preference or composition quality. Notes and phrases within one work are correlated. This is a small set of European classical scores and does not characterize other genres, instruments, or recording conditions.

[Complete portable weights](../../releases/quartetdraft/v0.1.0/verified-run/weights.json) · [Measured result](../../releases/quartetdraft/v0.1.0/verified-run/evaluation.json) · [Exact OpenScore provenance](../../releases/quartetdraft/v0.1.0/PROVENANCE.md) · [Source manifest](../../releases/quartetdraft/v0.1.0/source-manifest.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
