# Source and training reproduction

Gas Turbine CO and NOx Emission Data Set (2019), UCI Machine Learning Repository, [10.24432/C5WC95](https://doi.org/10.24432/C5WC95), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The dataset documents 36,733 yearly segmented hourly measurements from a gas turbine in Turkey. The downloaded archive has one CSV per year. The bundled example reserializes the first 16 original 2015 records into the declared statement of field order and does not reproduce any exact sample timestamps, because the original CSV lacks them.

    curl -fL 'https://archive.ics.uci.edu/static/public/551/gas%2Bturbine%2Bco%2Band%2Bnox%2Bemission%2Bdata%2Bset.zip' -o upstream.zip
    sha256sum upstream.zip
    python intakespool.py train upstream.zip reproduced
    diff -r verified-run reproduced

Archive SHA-256: 55fdb1acc25f05bd9c77aac285c424e9154ffb0dbf1bbadb56b69a1142231295. Individual archive-member hashes are in the evaluation. The original feature and target column relationships were preserved. Original release code and complete fitted artifacts are MIT; the upstream data and included CC BY sample remain separately attributed.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
