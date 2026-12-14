# SilhouetteDesk provenance

Pete Mowforth and Barry Shepherd, [Statlog (Vehicle Silhouettes)](https://doi.org/10.24432/C5HG6N), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The historical photographs and extracted features were prepared by J. P. Siebert at the Turing Institute. The actual files contain 846 measured rows, not the 946 displayed on the landing page. The original sample identifiers are not used; the demo adds ordinal case names to real held-out examples. Training vectors are redistributed as attributed derived model reference data, not claimed as original observations.

```sh
curl -fL 'https://archive.ics.uci.edu/static/public/149/statlog+vehicle+silhouettes.zip' -o upstream.zip
python silhouettedesk.py train upstream.zip replay
diff -r verified-run replay
```

Archive SHA-256: 66ca807d5be5e3403cf035a579e85113880c3019d6cde825670deff05a4a71e0. Python 3.10+ standard library, no model download, network dependency during inference, or real-time camera access.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
