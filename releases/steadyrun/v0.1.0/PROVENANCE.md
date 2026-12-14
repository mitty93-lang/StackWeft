# Source and training provenance

Schlimmer, J. (1985). Automobile. UCI Machine Learning Repository. [DOI 10.24432/C5B01C](https://doi.org/10.24432/C5B01C). See the [UCI source card](https://archive.ics.uci.edu/dataset/10/automobile) for the [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/) and its credit to 1985 Ward's Automotive Yearbook. We use only six physical/written specification columns and the recorded body-style label. We do not use prices, insurance loss, risk ratings or identifiers of owners. The demonstration includes six reformatted physical specifications and generated row IDs; the full UCI dataset is not bundled.

Exact archive: https://archive.ics.uci.edu/static/public/10/automobile.zip

SHA-256: `0360d2379d2d505540f0c43bfe0ada96244ad2662faf9dada1629824948294ec`. Only the exact `automobile/imports-85.data` file inside the ZIP is parsed. It contains 205 usable observations.

Fit, tuning and test are grouped by manufacturer with no overlaps. Class labels and measured static features come from the original source; the candidate model families are fitted on fit-only data. The tuning score is macro recall, with hit count as tie-breaker, computed on the classes observed in the tuning cohort. All final comparisons use the same test cases. No hardtop is represented in the test cohort. The archive is historical, not a complete modern inventory.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
