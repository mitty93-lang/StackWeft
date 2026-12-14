# ChorusTune data and replay

Juan Colonna, Eduardo Nakamura, Marco Cristo and Marcelo Gordo (2015), [Anuran Calls (MFCCs)](https://doi.org/10.24432/C5CC9H), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original features were measured across real segmented frog calls, not simulated. Bundled examples are measured MFCC values and recording summaries; the model learns family labels, rather than the source specimen or location. No audio recordings are bundled.

```sh
curl -fL 'https://archive.ics.uci.edu/static/public/406/anuran+calls+mfccs.zip' -o original.zip
python chorustune.py train original.zip replay
diff -r verified-run replay
```

Archive SHA-256: f440702d581b8d7edf2cd7ed336abe3211fc686792eef3b2665a6f3008bbbc81. The actual target CSV is `Frogs_MFCCs.csv`, including original headers with space-padded one-digit features. The training routine checks exact source bytes, counts and recorded-label consistency before fitting. Whole recording IDs determine independent partitions. Public source IDs are not features.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
