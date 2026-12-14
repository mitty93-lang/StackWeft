# ParallelProof v0.1.0

ParallelProof imports authentic position-aligned FLORES translations into a portable six-language case collection. It freezes a checksum for each exact segment, then rejects missing locales, duplicate IDs, changed text and swapped segments when checked against a trusted manifest. A separately trained language-ID model can flag apparent locale confusion, but does not decide whether a translation is correct.

    python parallelproof.py pin verified-run/fixture.json
    python parallelproof.py verify verified-run/fixture.json verified-run/fixture-manifest.json
    python parallelproof.py qualify verified-run/fixture.json verified-run/fixture-manifest.json verified-run/weights.json
    python -m unittest -v

Import the full supported author release with:

    python parallelproof.py extract flores200_dataset.tar.gz devtest --limit 1012 > cases.json
    python parallelproof.py pin cases.json > manifest.json
    python parallelproof.py verify cases.json manifest.json

Six supported Latin-script languages: Bosnian, Croatian, Czech, Polish, Slovak and Slovenian. Catalogue SW-28-06, FLORES-200 SWO-0374 exact matched multilingual text subset, not 200-language coverage, translator-quality scoring, or speech support. A manifest checks consistency with trusted source, not linguistic quality.

[Model card](MODEL-CARD.md) · [Data source and replay](PROVENANCE.md) · [Complete weights](verified-run/weights.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
