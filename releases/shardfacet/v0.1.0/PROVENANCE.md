Mallah, Charles; Cope, James; and Orwell, James, [One Hundred Plant Species Leaves Data Set](https://archive.ics.uci.edu/dataset/241/one+hundred+plant+species+leaves+data+set), UCI, CC BY 4.0. Shape descriptors originate in genuine leaf specimens collected at Kew, per the original README. No images redistributed. Numerical examples are scaled published observations; original software and model weights MIT.

    curl -fL 'https://archive.ics.uci.edu/static/public/241/one+hundred+plant+species+leaves+data+set.zip' -o source.zip
    python shardfacet.py train source.zip replay
    diff -r verified-run replay

The source archive SHA-256 is 2313a70de450a8a6b81696174f52be1c037090af53b37c6a6313f11245e5fd4c.
