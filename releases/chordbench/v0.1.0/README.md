# ChordBench v0.1.0

Look up common next chord changes in an archived harmony corpus, then create a one-second PCM WAV to audition any major or minor triad. A suggestion is a ranked transition, not a generated song or an automatic edit. No audio player, service or DAW is controlled.

    python chordbench.py predict verified-run/weights.json verified-run/fixture.json
    python chordbench.py audition F#m preview.wav

Requires Python 3.10 or later. To audition a suggested chord, enter its equivalent named triad, for example C for C major or Dm for D minor. Audition rejects unsupported symbols and refuses to overwrite files. Rare corpus symbols remain in recommendations rather than being silently simplified. This is the local harmony-reference and audition subset of studio production assistance (SW-19-06), not an equivalent of any general production suite.
