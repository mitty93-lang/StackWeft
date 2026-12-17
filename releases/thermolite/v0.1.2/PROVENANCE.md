# Training source

Romeu-Guallart, P. and Zamora-Martinez, F. (2014), SML2010, UCI Machine Learning Repository, [DOI 10.24432/C5RS3S](https://doi.org/10.24432/C5RS3S). Attribution and collection context: [UCI source card](https://archive.ics.uci.edu/dataset/274/sml2010). Data and adapted CSV examples remain [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original archive is not redistributed in this package.

Exact upstream link: https://archive.ics.uci.edu/static/public/274/sml2010.zip

Expected SHA-256: `c270da7bca968dba4c117c3580b56d49a5031afea5cbf483951aa21f174545fa`

Both published files comprise actual 15-minute averaged indoor-house observations. We use their measured dining-room, other-room and outside temperatures and solar irradiance. We retain small negative irradiance readings as recorded sensor offsets rather than substituting zero. We do not use any occupancy, motion, identities, automation controls, forecast-temperature fields or future measurements as features. We select exact one-hour lags and one-hour outcomes within each UTC day, exclude incomplete rows, fit on the oldest three quarters of dates from file 1, select model form and default on later file-1 dates, and use file 2 only as later held-out observations. Example CSVs contain a subset of four measured quantities and UTC timestamps from one observed test day, reformatted with explicit unit labels; outcomes are in a separate CSV.

Code credit: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
