# IndicatorGraph Workbench v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. First-party local source; complete attribution license and historical MIT terms are supplied.

## Purpose and intended users
Local library curators, small teaching collections and classroom graph exercises can create a pinned catalogue of fictional collections, items and subjects, search titles, inspect explicitly linked objects, propose and separately review new relations, withdraw previously accepted local relations, and export interoperable directed graph data. The original source remains untouched. A graph path is a sequence of recorded edges, not an inferred fact or a recommendation.

StackWeft SW-11-05 Knowledge graph platforms, domain Retrieval and enterprise knowledge. SWO-0537 Apache Jena semantic web framework is a named market reference; the Workbench provides a single-workstation, offline typed catalogue graph with GraphML exchange. It is not a Jena installation, SPARQL engine, full graph-database service, cloud integration or broad vendor parity. Only fictional non-sensitive catalogue content is supported by these demonstration exercises; no real people, behavioral data, surveillance, identity inference, model training or provider calls.

## Installation and architecture
Python 3.10+ with built-in SQLite, JSON, XML, CSV and ZIP; no external package or server. Extract the archive into a private local directory. Verify exact payloads: `python -B package.py --verify`. Run native regression suite: `python -B test_graphdesk.py`.

```
Pinned JSON catalogue -> exact bounded node/relation validation
                      -> immutable baseline in SQLite event ledger
                         + explicit proposal (typed link + local evidence label)
                         + separate accept/reject/withdraw with exact proposal hash
                      -> active directed graph, no pending/rejected relations
                      -> lexical title search / bounded shortest-path exploration
                      -> GraphML, JSON, CSV, HTML + SHA256SUMS
                      -> exact recipient replay from retained DB/head
```
Original IndicatorGraph v0.1.0 performs deterministic title token matching. The preserved offline lexical subset applies its exact title validation, Unicode NFKC/case-fold/token/stopword rules only. Historical source is retained as inert .txt reference, not executed; no fetching dependency, model, training content or weights included. Graph types and curator state are explicit new behavior. A SQLite transaction with expected external head prevents silently competing writes. Each local action replays the complete ledger; intended for moderate catalogue size, not massive hosted graphs.

## Quickstart: fictional Paper Museum
In a terminal from the extracted directory (POSIX examples):
```sh
DB=paper-museum.sqlite
python -B graphdesk.py --db "$DB" init fixtures/fictional.json --pin 6247734d7643b405f9eea6fbd47e4006ff37866ea7affcb73827c3e71ed291b0
# Copy returned exact head from successful init:
HEAD=REPLACE_WITH_PRINTED_HEAD
python -B graphdesk.py --db "$DB" find "paper exhibit" --head "$HEAD"
python -B graphdesk.py --db "$DB" path collection art --max-hops 3 --head "$HEAD"
python -B graphdesk.py --db "$DB" path color craft --head "$HEAD"
python -B graphdesk.py --db "$DB" propose new-color-tag color tagged craft fixture-note --head "$HEAD"
# Save both returned values from propose:
HEAD=REPLACE_WITH_NEW_HEAD
PROPOSAL=REPLACE_WITH_PROPOSAL_SHA256
python -B graphdesk.py --db "$DB" status --head "$HEAD"
python -B graphdesk.py --db "$DB" path color craft --head "$HEAD"
python -B graphdesk.py --db "$DB" decide new-color-tag accept --proposal-pin "$PROPOSAL" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B graphdesk.py --db "$DB" path color craft --head "$HEAD"
python -B graphdesk.py --db "$DB" export museum-reviewed.zip --head "$HEAD"
python -B graphdesk.py --db "$DB" verify museum-reviewed.zip --head "$HEAD"
python -B graphdesk.py --db "$DB" decide new-color-tag withdraw --proposal-pin "$PROPOSAL" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B graphdesk.py --db "$DB" path color craft --head "$HEAD"
```
The exact fictional baseline has seven nodes and six directed edges. Search returns color/fold first, then card/collection/craft. The collection-to-art path is three hops e-one, e-three, e-four. Color-to-craft is initially unreachable, remains unreachable while the exact new relation is pending, becomes a one-hop path after explicit acceptance, and becomes unreachable after withdrawal. The earlier bundle intentionally does not verify against a later workspace head. Keep a separately pinned consistent DB backup to verify historical packets.

## User workflow and native command reference
All invocations begin `graphdesk.py --db PATH`.
- `init SOURCE --pin SHA256`: validates complete source in an absent workspace, returns initial head.
- `find QUERY --head H`: read-only title search, matching exact normalized indexable words, ordered by number of matched terms then node ID, max 50. No model or semantic inference.
- `path START END [--relation TYPE ...] [--max-hops N] --head H`: shortest directed recorded path, using active edges only, explicitly bounded 0–12 hops, default 8; all types used unless narrowed. Returns reachable/hops/explicit edge list; unreachable means within this selected graph and bound only. Stable neighbor order breaks ties; no reverse or transitive edge is added. Zero-hop path from an existing node to itself is valid.
- `propose ID SOURCE RELATION TARGET EVIDENCE --head H`: records one pending proposal, returns new head and exact proposal digest. EVIDENCE is only a user-declared fictional local reference identifier, not a validated source proof.
- `decide ID accept|reject|withdraw --proposal-pin SHA256 --head H`: accept/reject only pending, withdraw only previously accepted local relation; immutable baseline cannot be modified. New relation approval is a local curator state marker, not authenticated human identity. Duplicate active/pending triples and IDs held. Rejected/withdrawn proposals cannot be silently reused; a new explicit ID may propose that same triple after rejection or withdrawal.
- `status --head H`: node/baseline/active edge counts and all proposal states.
- `export ABSENT_ZIP --head H`: writes active graph and separate proposal histories. Pending proposals are visible separately, never added to traversal or active GraphML/CSV.
- `verify ZIP --head H`: read-only exact report replay. Every non-init action requires independently retained expected current head.
- Valid operations emit JSON and exit 0; malformed input, wrong digests, stale state, duplicate relation, invalid transition, cycle, occupied destination and changed report emit stderr diagnostic and exit 2. A valid unreachable path is exit 0 with reachable false.

## Data schema and relation model
UTF-8 JSON exactly schema/nodes/edges; max 2 MB, 1–1,000 nodes and 0–5,000 baseline edges, plus up to 5,000 local proposals per workspace. Node objects exactly id/kind/title. ID/evidence labels lowercase ASCII beginning with a letter, max 64 chars, otherwise letters/digits/underscore/hyphen. Titles printable 1–350 chars via original title validator. Every directed edge exactly id/source/relation/target/evidence, endpoints must exist and differ. Types:
- contains: collection -> item
- tagged: item -> topic
- related: item -> item
- broader: topic -> topic; active broader subgraph must remain acyclic.
No inferred inverse edges, no arbitrary RDF predicates or user-supplied executable queries. Related cycles are allowed and bounded traversal avoids revisiting nodes. Duplicate source/relationship/target triples are invalid in the baseline or pending/active local layer. A proposal closing a broader cycle may be reviewed but cannot be accepted.

Minimal example:
```json
{"schema":"indicatorgraph.workbench.v1","nodes":[{"id":"box","kind":"collection","title":"A fictional box"},{"id":"card","kind":"item","title":"Paper card"}],"edges":[{"id":"edge-one","source":"box","relation":"contains","target":"card","evidence":"fictional-example"}]}
```
A source author must supply lawful fictional/non-sensitive content. No third-party titles or personal data are required. The source graph remains fixed for this workspace; change its catalogue by creating a new independently pinned workspace. There is deliberately no public publishing or source modification command.

## Exchange bundle and persistence
graph.json provides exact source hash, saved external head, typed nodes, only active edges and a distinct proposal-state ledger summary. graph.graphml is a plain XML GraphML directed graph with title/kind/relationship/evidence/status attributes; native parser tests confirm expected node and edge counts. edges.csv interoperable exact IDs and relation labels. review.html is a static readable table with escaped titles, no scripts or external assets. SHA256SUMS covers all four payloads. The source bytes themselves are not copied to bundle; the JSON graph includes authored catalogue content and proposal details, so share only appropriate data. Export makes no network call or actual print. No official GraphML schema validation or actual third-party graph import is claimed.

The local database retains source bytes and every explicit proposal/decision event. POSIX init requests mode 0600. Store DB and external head in trusted local storage; back up consistently with no active writers or via SQLite backup API. Exact independent head checks detect edited/truncated history relative to that pin, not a malicious actor able to replace both DB and trusted head. No external signatures or authentication. No automatic migration, graph synchronization, or damaged state repair.

## Troubleshooting
- Wrong source digest: compare intended exact source from a trusted retained pin.
- Wrong or stale head: recover latest successful command receipt; do not invent a reset.
- Invalid relation: check endpoint kinds; no self link, duplicate live relation or unknown endpoint.
- Cannot accept broader proposal: this would create an active broader cycle; explicitly reject or preserve pending evidence. No implicit rerouting.
- Missing path: inspect title/edge IDs, exact directed relation filter and max hop limit; pending/rejected/withdrawn links do not count.
- Bundle mismatch: report unverified copy, retain original state; write a fresh absent filename. If storage fails mid-output, abandon the new incomplete file and use a fresh path.
- Malformed ledger: restore independently pinned known consistent backup; no repair attempted.

## Qualification and version history
Five fresh native tests cover actual CLI source, lexical search, pending-to-active-to-withdrawn path, rejected link, cycle acceptance hold, type/duplicate/unknown/self/source-invalid guards, exact GraphML/CSV/JSON/report manifest and no-overwrite/bad packet hold, two simultaneous stale writers, truncation/altered history. A separate exhaustive DFS simple-path reference compares all 49 ordered node pairs across three relation filters and five hop limits (735 checks). The seven-node source is fictional, not claims about actual people or world locations. The historical IndicatorGraph v0.1.0 remains unchanged. This is the v0.1.0 local Workbench product, with explicit curator graph lifecycle; no broader service/model-quality claim.

See PROVENANCE.md and exact historical MIT plus canonical attribution.
