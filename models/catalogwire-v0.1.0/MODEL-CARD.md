# CatalogWire station-coverage reference

Estimates the historical catalogue's reported azimuthal gap as a reference for comparing archived rows. It does not predict earthquakes, shaking, magnitude, safety, or station availability. It reports observed, historical reference and whether a sufficient geographic/depth bucket existed.

2,860 genuine records came from the USGS historical FDSN catalogue. After excluding missing reported gap, the chronological fit/development/holdout counts were 1,876 (2018–2021), 446 (2022), and 520 (2023). The development-selected model uses support-qualified latitude and depth bins, with a pooled fallback, and was refitted through 2022. On the 520-row holdout its mean absolute gap error was 17.385577 degrees, versus 17.950962 depth-only, 18.655769 latitude-only, and 19.003846 pooled. Selection used 2022 alone. The archive is restricted to recorded magnitude 5.5+ events; there is no demonstrated applicability to other snapshots or event populations.

Functional reference: the [USGS FDSN Event API](https://earthquake.usgs.gov/fdsnws/event/1/) documents CSV query parameters and records. CatalogWire implements offline typed validation and archival inspection, not an official USGS client.

[Provenance](../../releases/catalogwire/v0.1.0/PROVENANCE.md) · [Weights](../../releases/catalogwire/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/catalogwire/v0.1.0/verified-run/evaluation.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
