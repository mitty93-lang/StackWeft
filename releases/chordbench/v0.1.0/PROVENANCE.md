# Source and replay

[UCI Bach Choral Harmony](https://archive.ics.uci.edu/dataset/298/bach+choral+harmony), Daniele P. Radicioni and Roberto Esposito as documented in the upstream source metadata. Corpus supplied under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Original software and fitted model weights MIT; upstream corpus remains separately licensed. This package contains learned chord transitions and a chord label fixture, not recordings or a copied score.

    curl -fL 'https://archive.ics.uci.edu/static/public/298/bach+choral+harmony.zip' -o source.zip
    python chordbench.py train source.zip replay
    diff -r verified-run replay

Exact source SHA-256 6b5a0d52262839ead7605b8b95f455d464299a245638f44990fcb443bd0f4aaf.
