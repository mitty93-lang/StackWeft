# FleetFuelDesk v0.1.0

FleetFuelDesk lets a fleet analyst import archived EPA certified configurations, link a local roster to exact certification IDs, and generate a fuel-efficiency comparison. It stores specs and roster in SQLite, checks independent batches atomically, and rejects unknown certification IDs or conflicting versions instead of silently reassigning vehicles.

    python fleetfueldesk.py import fleet.sqlite verified-run/fixture-specs.json
    python fleetfueldesk.py register fleet.sqlite verified-run/fixture-roster.json
    python fleetfueldesk.py report fleet.sqlite verified-run/weights.json
    python -m unittest -v

The example aliases are based on genuine archived EPA IDs, not an actual organization or observed fleet. Reports preserve official combined MPG alongside US gallons per 100 mi and a clearly labeled historical model reference. To import other supported years, extract exact certification data with the archive command described in PROVENANCE.md. Read-only reporting never changes the roster.

SW-23-04 [Samsara AI Fleet Management SWO-0045](https://www.samsara.com/products/platform/ai-fleet-management), fuel inventory/certified-comparison subset only. No telematics, maintenance actions, video, routing, driver monitoring or hosted integrations. Certified MPG is not measured in-service fuel consumption.

[Model card](MODEL-CARD.md) · [Provenance](PROVENANCE.md) · [Complete weights](verified-run/weights.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
