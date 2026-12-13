# Provenance and reproduction

Chen, S. (2017). [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G). UCI Machine Learning Repository, CC BY 4.0. Air-quality observations were collected by the Beijing Municipal Environmental Monitoring Center; weather observations come from the China Meteorological Administration. We subset to one station and eight inputs, treat `NA` as missing, choose a feature/penalty combination on development data and fit new coefficients. Original full source is not redistributed. The example subset is redistributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

1. Download the [exact UCI source ZIP](https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip). SHA-256 `b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4` (8,192,212 bytes).
2. In the extracted software directory run `python airgapcal.py train /path/to/source.zip --out reproduced`.
3. Compare `reproduced/weights.json` and `reproduced/evaluation.json` to `verified-run/`. The reference outputs were byte-for-byte reproduced by a second complete training pass. Exact input CSV SHA-256 is `a94fbcfc71708b6ffdc033360163d91efb7f675e496f6b5860929aa96b96351b`.

Dates are site-local unzoned timestamps from source, without inferring calendar timezone. No examples were generated; test fixtures alter real records only when checking error or missing-data handling. Trained model and baselines see no future dates, ground-truth PM2.5 at inference, other-station sensors, or clinical outcomes. Estimated outputs do not replace observations.
