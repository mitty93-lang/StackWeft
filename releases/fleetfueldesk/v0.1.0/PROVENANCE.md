The U.S. Department of Energy and Environmental Protection Agency [Fuel Economy Data](https://www.fueleconomy.gov/feg/download.shtml) is the source of official certified ratings. This vintage is the authentic raw vehicles.csv retained by [Hadley Wickham’s fueleconomy R repository](https://github.com/hadley/fueleconomy/blob/d590bcf6ccca63b6219525bf1964c2fc38daa460/data-raw/vehicles.csv), commit d590bcf6ccca63b6219525bf1964c2fc38daa460. It is not the separately revised current live federal dataset. The fixture retains only attributed factual federal certification fields; no full-source redistribution. Preserve EPA/DOE source identity. Original tools/model MIT.

    curl -fL https://raw.githubusercontent.com/hadley/fueleconomy/d590bcf6ccca63b6219525bf1964c2fc38daa460/data-raw/vehicles.csv -o vehicles.csv
    sha256sum vehicles.csv
    python fleetfueldesk.py extract vehicles.csv 2014 > selected-configurations.json
    python fleetfueldesk.py train vehicles.csv replay
    diff -r verified-run replay

Source SHA-256 8b320f1abec423b5d92629c1f1a9790bf76b71880a9b60058b4afe9b2df0a088; size 11,923,340 bytes. Two independent pinned downloads matched. The ZIP input variant accepts a single official vehicles.csv member with the same column contract.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
