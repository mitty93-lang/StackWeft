# FleetWindow v0.1.0

**Turn an hourly bicycle-rental outlook into a capacity plan you can review.** An operations analyst supplies the day’s expected weather, service hours and capacity rules. FleetWindow forecasts hourly rentals, shows how many service units to provision by hour under those rules, and compares the plan with a calendar-only alternative. A unit means a configurable block of abstract throughput. The tool does not schedule named employees, dispatch bikes, or connect to any system.

## Run it

Use Python 3.11 or later. There are no dependencies or API keys. From the extracted directory:

```sh
python fleetwindow.py compare verified-run/example.json
python fleetwindow.py plan verified-run/example.json --export reviewed-plan.json
python -m unittest discover -v
```

`compare` shows both views. The provided example is a measured day from Seoul with a clearly labeled planning scenario. For your own day, copy the example, replace the date and all 24 weather/hour records, and supply your own throughput assumptions. Export creates a reviewable JSON file and refuses to overwrite an existing one. Use `plan --calendar DAY` to review just the baseline plan.

## Read the outputs

- `forecast` is the point prediction, not the number of bikes in inventory. `planning_load` applies a development-selected 150% forecast buffer; it is not a probabilistic bound. `planned_units` lists exact hourly integer capacity chosen for that design load.
- `unit_hours` must fit the cap. `uncovered_proxy` is the nonnegative gap between the design load and assigned abstract capacity; it is not observed lost business. `objective` also charges declared changes in capacity and unit-hours.
- Weather uses °C, percent humidity, MJ/m² solar, mm rain and cm snow. Hours use the historical local civil clock, with 24 ordered records; the input contract does not model daylight-saving transitions. Closed hours get zero forecast and zero capacity.

The dynamic program considers every feasible per-hour level in scope, tracking the previous level and used daily hours. It minimizes a declared additive proxy including the cost to return to zero after the last hour. Ties pick the lexicographically first schedule. An independent brute-force test confirms the solution on a small case.

## What the test found

After separating July–August for development, the September–November holdout contained 2,184 hours, of which 1,937 were operating hours. With measured weather, forecast mean absolute error was **294.06** rentals/hour versus **402.95** for the calendar-only model. Under the fixed scenario, the observed-rental shortfall proxy was **799,878** versus **807,444**, and weighted cost **2,708,974** versus **2,739,182**, approximately 1.10% lower. That compares two modeled plans on the same actual counts, not observed operations or financial returns. There is no guarantee of performance with next-day weather forecasts, other years or networks.

[Model card](MODEL-CARD.md) · [Training source and attribution](PROVENANCE.md) · [Evaluation data](verified-run/evaluation.json) · [Complete trained weights](verified-run/weights.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT code; measurement data: CC BY 4.0, credited in [NOTICE](NOTICE).
