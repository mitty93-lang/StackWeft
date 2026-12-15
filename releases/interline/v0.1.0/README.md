# Interline v0.1.0

Interline lets a timetable integrator verify that two published route legs connect at an explicitly declared interchange on a particular agency service date. It joins the original calendar, route, trip, stop and sequence identifiers; preserves GTFS post-midnight service times; and reports the original pair and wait rather than guessing a connection by stop name or proximity.

This covers the offline GTFS schedule-transfer interchange subset of SW-23-06, Systems integration. It is a data validation and integration tool, not live trip planning. The caller declares the routes, boarding and alighting stops, transfer stop pair, departure window and permitted minimum and maximum wait. No assumed walking route, guaranteed physical transfer, accessibility, delay, fare or realtime status is reported. The exporter needs no network or external packages.

## Try the exact agency sample

Use Python 3.10+ from the unpacked ZIP:

    python -B interline.py ccrta-demo.zip fixture-plan.json
    python -B interline.py ccrta-demo.zip fixture-hold-plan.json
    python -B -m unittest discover -v

The first run finds precisely one eligible connection between published CCRTA fixed-route trips on service date 2026-12-15. Route 28's trip 7_2261035 departs 11:50:00 and arrives at the declared transfer stop 11:52:28. Route 27's trip 7_2264997 departs at 12:02:01 and arrives 12:02:30. The transfer wait is 573 seconds. With a stricter 600-second requested floor the same source produces no qualifying connection. Those are timetable entries, not observed transportation or live travel advice.

An independent relational join over the unchanged agency fields reproduces both IDs, the four timestamps, and the 573-second wait. The original full feed replay and the packaged one-date/two-route subset yield identical matched windows. The fixture is deliberately limited to this date and scope and marked as such.

## Integrating other pinned files

Use the exact source hash, the example JSON contract, and publisher stop/route IDs. Use GTFS service dates as YYYYMMDD and HH:MM:SS agency-service-clock times (including hours 24 through 47). Rows beyond the witnessed calendar date range reject the request. A covered date with no matching scheduled service or eligible transfer returns exit 3. Exit 2 rejects corrupt evidence and unsupported transfer rules. Frequency-based departures, proximity-based links, interpolated times, flexible pickup, in-seat continuity, and route-specific transfer precedence are outside this implementation. A published simple minimum transfer can tighten the caller's floor; a prohibited transfer excludes the pair. The caller must select an appropriate interchange and confirm separately that it is usable.

Source: Corpus Christi Regional Transportation Authority (CCRTA), [official static schedule download and licence](https://www.ccrta.org/knowledge/gtfs-feed), CC BY 4.0. Published full archive GTFS_CCRTA_20260819_20270117.zip, SHA-256 92935f9742c813bcebea5b85e637a2d4963143011641c86f6637e27f8056fdb3. The ZIP fixture filters to the two chosen routes and one day and preserves their published schedule fields, with shortened tables and normalized CSV encoding. Reproduce from the original archive with **python -B fixture.py source.zip full-plan.json regenerated.zip** and compare byte-for-byte. See the [official GTFS Schedule Reference](https://gtfs.org/documentation/schedule/reference/). No affiliation with CCRTA is claimed.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original source MIT. Agency-derived fixtures and evidence remain CC BY 4.0; original data credit retained.
