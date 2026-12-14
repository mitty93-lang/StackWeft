# Data provenance and independent replay

- NOAA NCEI Climate at a Glance national monthly average air temperature, contiguous US, January 1895 to December 2024. Downloaded 2026-12-14 from the [official CSV](https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/national/time-series/110/tavg/1/0/1895-2024.csv).
- SHA-256 `04b45e47780a71d53d84e67aa1f6bb7629a4bbb5344972236bbba519f5578bf2`, 20,181 bytes. Identical original bytes are bundled at `data/noaa-conus.csv`. NOAA can revise the live series; a revised file is not this release's training vintage.
- Cite Russell S. Vose, Scott Applequist, Mike Squires, Imke Durre, Matthew J. Menne, Claude N. Williams Jr., Chris Fenimore, Karin Gleason, and Derek Arndt (2014), NOAA Monthly U.S. Climate Divisional Database (nClimDiv), NOAA National Climatic Data Center, [10.7289/V5M32STR](https://doi.org/10.7289/V5M32STR), specified subset and access date above.
- The federal NOAA national statistical series is publicly reusable with attribution under the [NCEI Open Data Policy](https://www.ncei.noaa.gov/sites/default/files/2023-12/NCEI%20PD-10-2-02%20-%20Open%20Data%20Policy%20Signed.pdf). This release redistributes no raw contributing station series or NOAA marks. MIT applies to original software and model artifacts, not a relicensing of NOAA data.

```sh
python climateindex.py train data/noaa-conus.csv reproduced
diff -r verified-run reproduced
```

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
