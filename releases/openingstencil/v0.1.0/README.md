# OpeningStencil v0.1.0

OpeningStencil shows what players commonly did next after a recorded chess opening. Give it up to five moves in standard algebraic notation, and it ranks continuations by what players actually played in a public historical sample. Use it to make an opening exercise or start a discussion about unfamiliar options. It is not a chess engine and does not judge move quality or legality.

## Run it offline

Extract the ZIP, open its folder and use Python 3.11 or newer:

```sh
python openingstencil.py rank verified-run/example.json
python openingstencil.py quiz
python openingstencil.py check practice-1 Nf3
python -m unittest discover -v
```

Input is JSON with a `moves` array, such as `["e4","e5","Nf3"]`. Output includes observed historical counts and comparative scores. Prefixes that are not covered return no suggestions. Only moves actually seen after the exact supplied prefix can be ranked, even when shorter context contributes to their order. The quizzes use genuine held-out game fragments; a different move does not mean a worse or illegal move. The check example shows how to submit a guess; its correctness depends on the stored game.

[Model card](MODEL-CARD.md) · [Data provenance](PROVENANCE.md) · [Complete weights and replay fixtures](verified-run/)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
