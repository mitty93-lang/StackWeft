# Dataset attribution

Hadi Fanaee-T (2013), *Bike Sharing*, UCI Machine Learning Repository, [DOI 10.24432/C5W894](https://doi.org/10.24432/C5W894), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original work credits Hadi Fanaee-T and João Gama. Source archive retrieved December 12, 2026: [UCI ZIP](https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip).

Original archive SHA-256: b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401. Source day.csv SHA-256: a6bcf826782d3c0fbfdcbeead17cd0884185a0dafe8ff10cd48a874ee7ba18be.

This package extracts only dteday and cnt fields, renames them date and rentals, and normalizes line endings. It preserves all 731 daily totals. It does not ship the hourly file, rider subgroups or realized weather. The released CSV and example remain attributed to UCI's dataset; StackWeft's code and weights use MIT.

StackWeft: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
