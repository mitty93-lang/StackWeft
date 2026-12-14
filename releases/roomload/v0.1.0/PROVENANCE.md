# Source and provenance

RoomLoad was created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

- Hebrail, G. and Berard, A. (2006), [Individual Household Electric Power Consumption](https://archive.ics.uci.edu/dataset/235/individual%2Bhousehold%2Belectric%2Bpower%2Bconsumption), UCI Machine Learning Repository. [DOI 10.24432/C58K54](https://doi.org/10.24432/C58K54). Data: CC BY 4.0. Reported location is Sceaux, France, without reuse of street address, customer identifier, or names of household members.
- [Exact source ZIP](https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip), SHA-256 `9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff`, contains `household_power_consumption.txt`.
- Example adapts eight measured clock-hours: sums one-minute records to hours, normalizes timestamps, intentionally withholds four third-circuit values, and renames circuits to readable descriptions. Raw one-minute data are not redistributed.
- Engineering context: the U.S. Department of Energy [Energy Saver guide](https://www.energy.gov/sites/default/files/2022-08/energy-saver-guide-2022.pdf#page=32) describes residential energy-management monitoring of whole-appliance and whole-home usage. RoomLoad is offline analytics only with manually supplied measurements and no device-control functionality.
