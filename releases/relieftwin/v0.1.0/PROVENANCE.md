# Data and exact training

Kaul, M. (2013). [3D Road Network (North Jutland, Denmark)](https://doi.org/10.24432/C5GP51). UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source elevations were derived by the dataset creator from publicly available Danish laser-scan measurements registered to an [OpenStreetMap](https://www.openstreetmap.org/copyright) road network. Road locations © OpenStreetMap contributors, ODbL; no raw road graph or OSM identifiers are redistributed. The fitted surface derives from grouped elevation observations, and the CLI example retains four genuine source coordinate pairs with their source attribution.

1. [Download the pinned UCI archive](https://archive.ics.uci.edu/static/public/246/3d+road+network+north+jutland+denmark.zip), 20,674,055 bytes, SHA-256 `f68d145d85ea5df3e26bb0c218fe6789ab634786b7a67e16c0fc1a3efe5ac2a6`.
2. Run `python relieftwin.py train /path/to/source.zip --out reproduced`. Trainer verifies both the archive and its `3D_spatial_network.txt` member, SHA-256 `d83303a61dc3c9d0842df2c7e5b496ec29aafa2080a430253acb8411cae789dc`.
3. Compare `reproduced/weights.json` and `reproduced/evaluation.json` against the package's matching `verified-run/` files. Code is standard-library Python; fitting reads only points and elevation, not route IDs. Source order fixes the sampled evaluation rows.

The source pairs are recorded in degree-like geographic values (e.g., 9.35 and 56.74), which this narrow local model uses directly. Source default metadata refers to Google-format coordinates; this package requires degrees, not raw projected metre units or arbitrary CRS. No real road geometry, test elevation targets, additional maps, or synthetic training points are bundled.
