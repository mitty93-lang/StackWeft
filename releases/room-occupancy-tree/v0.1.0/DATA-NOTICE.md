# Data rights and transformations

Adarsh Pal Singh and Sachin Chaudhari (2018), [Room Occupancy Estimation](https://doi.org/10.24432/C5P605), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retrieved 2026-12-13. This archive redistributes one holdout vector rounded to binary32 and omits the time and original label. The full dataset is retrieved separately. MIT applies to StackWeft code and model, not the source readings.

The pinned archive SHA-256 is `a0db79ee96ea297c22458ac77a28fba20d41246e75d24b2655ca3ab624cc08fd`; the CSV digest is `c090ee5c94b61762bfec9d22767864490b51030f98cca030f02822468db25d9c`. Only four light readings, CO₂ and its slope are used. The target is binary (count greater than zero), not headcount. Exact binary32 feature vectors keep their earliest input occurrence; 5,175 repeated vectors were discarded across splits. This rule removes overlap but changes the evaluated distribution relative to live readings. Training, validation and heldout use non-overlapping calendar days from the same room.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
