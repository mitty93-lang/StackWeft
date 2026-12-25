# PaperIndex Classroom v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Purpose

A local classroom exercise in authoring a small bibliographic topic catalogue. Students use invented paper cards and explicitly chosen topic labels to learn the distinction between normalization collisions and actual record identity. Teachers author a topic vocabulary and cards, obtain a source-bound review, explicitly retain separate cards whose title words collide, and choose each card's topics or omit it. The result is a navigable static HTML topic index and exact edition JSON. No actual scientific data, author identity, classification, real-world discovery, model inference, recommendation, training or external service is used. This covers a bounded authored catalogue workflow within SW-26-06 Open science tools and repositories, with OpenAlex named market reference only; it is not product parity or connected to that service. Unlike FoldFence, no deduplication is performed: collision is an explicit human decision boundary. Unlike GalleryRoute, the index supports multiple authored topic memberships per card, not page-layout routing.

## Install and quickstart

Python 3.10+ standard library; extract to a writable folder. Windows use py -3.

    python -B studio.py review examples/lesson.json
    python -B studio.py build examples/lesson.json examples/decisions.json edition.zip
    python -B studio.py verify examples/lesson.json examples/decisions.json edition.zip

The supplied lesson uses four invented cards and three topic labels. Card-a and card-b share the same original lexical token sequence (circle, stars), but are separate authored cards. They are explicitly retained and assigned different topic lists. Card-c is assigned colors and numbers; card-d is omitted. Expected topics: shapes contains a,b, colors contains c, numbers contains b,c. Read the index.html from the extracted output locally or inspect edition.json. No automatic printing or opening is performed.

## Authoring and decisions

Copy the lesson JSON. Exact fields title, topics, papers. Title and labels are trimmed printable 1–100 character strings. Topics 1–20 are id/label objects; papers 1–60 are id/title objects. IDs are lowercase ASCII letter followed by up to 31 lowercase letters, digits or hyphens; each set unique. Use invented titles only, never actual records. Original native titlekey applies NFKC normalization, lowercasing, token extraction and stopword omission. No model is loaded; an empty normalized title is rejected. Matching title keys are warnings, not proof of duplication.

review SOURCE outputs JSON and exact collision groups. Save its stdout as a local review.json and use sha256sum review.json to populate review_sha256 in a decision document. The decision document has exact fields review_sha256, choices, collisions. choices maps every paper id to either one or more unique known topic IDs in explicit order or null to omit that card. Every collision group must appear in the same order, with exact ids and resolution retain-separate. Every member of a retained collision must have a nonnull topic assignment; omission of one or all members is held. Noncollision cards may still be omitted. To exclude a repeat entirely rather than retain the group, revise the source file intentionally and generate a new review. A stale review, missing decisions, duplicate tags or unknown tags holds. The example illustrates these exact fields.

## Architecture and output

Fictional lesson JSON → exact original source pin and lexical title grouping → review receipt → explicit digest-bound decisions → topic index and source-preserving edition. The independent explicit choices control every membership and no automatic selection occurs. build writes a fresh ZIP only with source.json, review.json, decisions.json, edition.json, index.html and manifest.json. The HTML includes escaped authored content and intra-document local links only, no scripts, external resources or network. Omitted titles are absent from edition and index but original source and review remain in the private full packet for independent replay. The intent is a private classroom packet, not a redacted export. Keep an independent copy of lesson and decision JSON for cross-check. verify regenerates the full packet from exact sources and rejects a different byte sequence, including modified and rehashed members or surplus data. Files are never overwritten; source changes require new review/decision and new output path. Digest is evidence, not identity/authentication.

## CLI and errors

review SOURCE prints current source-bound review; build SOURCE DECISION OUTPUT creates an exclusive new local archive; verify SOURCE DECISION PACKET checks exact byte replay read-only. No configuration files, DB, server, model, background tasks, actual learner records or independent persistent state outside these files. Input paths regular files only, max20 KB each; output path must be absent and parent exist. Exit0 success, exit2 held validation or filesystem error. Correct input or choose a new output; never edit the canonical source or existing packet as a workaround.

## Qualification and prior versions

    sha256sum -c SHA256SUMS
    python -B -m unittest -v
    python -OB package.py rebuilt.zip

Native CLI/replay, collision-member omission hold, stale review, strict schema, HTML escaping, 432 independent exact topic membership checks across 144 accepted assignments and 112 collision-member omission rejections and optimized manifest omission guards are verified. Same compression library for byte-exact rebuild. No browser/assistive tool qualification. Original PaperLoom v0.1.0 remains unchanged; only source and software license/provenance retained, no corpus or weights and no training/inference exercised. Canonical first-party attribution license remains exact for new work; see PROVENANCE.md and upstream/LICENSE. Private candidate.
