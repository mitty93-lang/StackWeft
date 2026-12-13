# StressLens v0.1.0

StressLens is a small offline pronunciation tutor for North American English. It asks you which syllable gets the main emphasis, checks your answer against the Carnegie Mellon pronunciation dictionary, and explains which vowel to emphasize. If you supply the sound sequence of another word, its model ranks which syllable most likely has primary stress.

## Try it

Extract the ZIP and use Python 3.11 or newer:

```sh
python stresslens.py quiz
python stresslens.py check banana 2
python stresslens.py rank verified-run/example.json
python -m unittest discover -v
```

The quiz shows each word and its vowels in order, without answers. The check command reports the correct vowel slot and an explanation. For **banana**, the answer is the second vowel. The ranking command takes a JSON `phones` array of uppercase ARPABET sound symbols without stress numbers (for example B AH N AE N AH). It supports 2–5 vowels. It does not record your voice, infer sounds from spelling, or judge your accent.

The included eleven-word practice set and example are from the actual dictionary. The model suggests rankings; use dictionary variants or a teacher where pronunciation differs. See the [model card](MODEL-CARD.md), [data source](PROVENANCE.md), and [weights and evaluation](verified-run/).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
