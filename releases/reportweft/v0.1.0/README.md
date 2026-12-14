# ReportWeft v0.1.0

ReportWeft drafts a citation-bearing Markdown brief from an exact archived World Bank country electricity-access dataset. It labels original observations separately from a retrospective calculated reference, leaves missing observations blank as “Missing,” and includes both source checksums. Copy the report into a document without losing its numerical provenance.

    python reportweft.py example verified-run/example.json verified-run/weights.json
    python reportweft.py report indicator.json countries.json verified-run/weights.json KEN 2021 2023 > kenya.md
    python -m unittest -v

The bundled example contains five authentic Kenyan indicator observations. The general report command checks both input hashes against the model and does not fetch or publish anything. Follow PROVENANCE.md for the exact archival data format and replay.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
