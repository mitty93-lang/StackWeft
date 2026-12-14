# Provenance

FleetWindow was created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

- Data source: Easwaramoorthy, S. (2020). [Seoul Bike Sharing Demand](https://archive.ics.uci.edu/dataset/560/seoul%2Bbike%2Bsharing%2Bdemand), UCI Machine Learning Repository, [DOI 10.24432/C5F62R](https://doi.org/10.24432/C5F62R), CC BY 4.0.
- Exact upstream [ZIP](https://archive.ics.uci.edu/static/public/560/seoul+bike+sharing+demand.zip), SHA-256 `139e9908f0a3544bb222386855c9ce107e96467306bb8e4ce936aab59e7baac4`. Contains `SeoulBikeData.csv`. Raw source is not redistributed. Bundle includes a selected and normalized real day as a worked input, the complete learned weights, and aggregate evidence.
- 8,760 citywide hourly observed rentals and measured weather, December 2017–November 2018. The counts are rentals completed, not unmet demand, inventory, staffing or availability.
- The general engineering reference for constrained shift-capacity planning is [Google OR-Tools' employee scheduling overview](https://developers.google.com/optimization/scheduling/employee_scheduling). FleetWindow independently implements a smaller exact integer problem for a single site/day without employee assignments; it neither uses OR-Tools nor calls Google.
