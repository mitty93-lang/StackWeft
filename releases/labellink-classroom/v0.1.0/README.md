# StackWeft LabelLink Classroom v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Purpose

A local teaching packet for authors learning explicit label and description relationships in static HTML. Define two authored versions of a set of invented readonly controls, inspect both static pages, and compare exact native rule findings. Separate printable worksheet and answer key explain which references are connected, missing or pointed at nonexistent targets. The original AnchorAccess checks arbitrary local HTML. LabelLink authors a bounded fictional comparison from a fixed declarative schema and preserves every chosen relationship instead of rewriting an actual page. This is SW-28-05 accessibility auditing within Accessibility and inclusion; Pa11y SWO-0494 is a named market reference only. No external service, model, arbitrary HTML, scripts, real records, submission, or accessibility conformance claim.

## Run

Extract into writable local directory. Python 3.10+ standard library, no account or external dependency.

    python -B labellink.py build EXAMPLE.json lesson.zip
    python -B labellink.py verify EXAMPLE.json lesson.zip df3462d7f36586ab5b33bd3eb2d5cb87ba4bb87992800834f41240a9fdef841b

For other sources use the digest printed by build. Open before.html and after.html locally, read worksheet.txt, compare the static labels, then use answer-key.txt and report.json. Example shape has incorrect label target and missing description target before, then connected label and description after. Color has missing label before and linked label after; its description becomes unlinked. Size introduces a missing description target after. The native before counts are broken-reference1, label-target1, missing-input-name2; after broken-reference1. Four previous findings resolve and one new finding appears. An unlinked description is deliberately shown and is not a broken-reference finding under native rule semantics.

## Author a lesson

    {"schema":"stackweft.labellink.lesson.v1","title":"Toy paper-card controls","controls":[{"id":"shape","label":"Paper shape","description":"Fictional hint","before":{"label_mode":"missing","description_mode":"missing-target"},"after":{"label_mode":"linked","description_mode":"linked"}}]}

Save as practice.json; build practice.json practice.zip. Root exactly schema/title/controls; schema stackweft.labellink.lesson.v1. Strict UTF-8 JSON ≤64 KiB, unique fields. Title trimmed printable1–120 chars. 1–32 controls, each exact id/label/description/before/after. IDs unique lowercase letter then lowercase letters/digits/hyphens max40. Label printable trimmed1–120, description1–300 chars. Each before/after exactly label_mode/description_mode. Label modes linked, missing, incorrect-target. Description modes linked, unlinked, missing-target. Both versions preserve authored labels and hints, except missing-label version omits its label element. All displayed text escaped; identifiers are strictly bounded, no user markup or code field.

## Method

Fixed readonly text input per control, unique generated IDs and literal links. Linked label points at the exact matching input; incorrect-target points at a deliberately absent label target; missing omits label. Description text is always authored/displayed; linked refers to its local paragraph, unlinked omits aria-describedby, missing-target points at deliberately absent target. The original native AnchorAccess audit runs on actual generated before/after bytes and its comparison lists resolved, introduced and retained rule fingerprints. Independent checks reconcile three fixed native rule counts from the declared grammar. No external resources or forms. These are illustrative static label candidates only, not general assistive-technology testing, full accessible-name computation, actual browser qualification or WCAG conformance.

## Output and recovery

Packet contains exact source.json, static before.html/after.html, worksheet.txt and answer-key.txt, report.json with original audits and changes, and manifest.json pinning six payloads. Build and verify share 8 MiB packet limit, checked before destination creation. Build requires fresh absent .zip and prints digest, exit0. Verify uses the separately retained digest and exact original source and compares entire bytes; repinned altered archive fails. Invalid data, occupied file, bound or replay rejection exits2. Oversize produces no new output. If storage is interrupted, rebuild to fresh name. Retain original source and trusted digest; hash is not a signature. No database, automation, live provider, user data or external communications.

## Qualification and rights

    python -B -m unittest -v
    sha256sum -c SHA256SUMS
    python -OB package.py fresh.zip

Five integrated tests cover all 81 before/after relationship combinations, independently parse 162 actual generated pages, verify native rule counts and no active or submit-capable markup, actual CLI source replay, altered/repinned packet refusal, invalid choices, shared bound before output and optimized missing/directory/symlink/omitted-entry manifest refusal. Exact source/rights from original AnchorAccess retained under upstream, no historical third-party web pages, data or benchmark execution. Same-runtime deterministic packaging with strict independent inventory and pinned original source/license. See PROVENANCE.md, upstream/LICENSE and canonical LICENSE-SYNTHICSOFT-ATTRIBUTION.
