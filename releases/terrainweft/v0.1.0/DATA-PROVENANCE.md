# Data provenance

Srinivasan, A. (1993). *Statlog (Landsat Satellite)*. UCI Machine Learning Repository.
[DOI: 10.24432/C55887](https://doi.org/10.24432/C55887) ·
[Dataset page](https://archive.ics.uci.edu/dataset/146/statlog%2Blandsat%2Bsatellite) ·
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

[Upstream ZIP](https://archive.ics.uci.edu/static/public/146/statlog+landsat+satellite.zip):
SHA-256 `7c54e0e11c872a1b0b647da370d596dcb06746159cce4121d92ccd70b7d7ce3c`.

This package recompresses the source splits independently with zero gzip timestamps.
The decompressed files are byte-identical to their source ZIP members:
- `data/sat.trn.gz`: `e896dc88a960fa2404160fc4c3cb3dc53fcf4afd80ba920bf2d261bd42d12613`
- `data/sat.tst.gz`: `4b9167b8a92baafafed7c8809aef86d0683a5e685c19d98d119fa6974f0f2479`

`data/example.txt` is the first measured test window with the label removed and
whitespace normalized. No synthetic rows were added. The satellite scene was not
reconstructed. Original distribution terms apply to data; project code and weights
are released under the repository MIT license.
