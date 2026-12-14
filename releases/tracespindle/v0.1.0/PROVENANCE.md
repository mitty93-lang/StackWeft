# Original archived measurements

Candanedo, L. (2016), Occupancy Detection, UCI Machine Learning Repository. [DOI 10.24432/C5X01N](https://doi.org/10.24432/C5X01N); the [UCI record](https://archive.ics.uci.edu/dataset/357/occupancy+detection) lists [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The associated study is by Luis Candanedo and Véronique Feldheim. The dataset includes one room's timestamped temperature, humidity, light and CO₂ sensor recordings and recorded binary occupancy labels. No personal identifiers, images, camera footage or real-time sources are included or used by this software. The worked sample retains public numeric measurements but converts absolute dates to relative seconds.

Exact UCI archive: https://archive.ics.uci.edu/static/public/357/occupancy%2Bdetection.zip

Expected SHA-256: `4ae3f46aa98eedff564a9f6924d1635173e2fd2c816004342a9be93076d3a81a`.

Training uses the original published training file, splitting off its two latest source-clock days for development. The two published test files were not used for tuning; the first is not a later forecast period. We excluded six records in test1 with exact source-time or four-input-vector overlap with the official training file; no record from test2 matched those conditions. This design neither separates rooms nor implies independent temporal samples. Full source is not redistributed; recorded numeric examples and derived weights retain the original CC BY 4.0 source credit.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
