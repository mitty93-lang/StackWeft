# GalleryRoute DocStudio v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. First-party local software with complete canonical attribution license and retained historical MIT source rights.

## Purpose and intended users
Local developer-documentation maintainers, small project authors and teaching-lab instructors can import an authored documentation draft collection, search locally, arrange pages into explicit ordered sections, exclude unreleased drafts, validate internal page references, review an exact layout, and export a navigable static HTML gallery. Source revisions show added, removed and changed pages and require separate explicit review. Nothing executes embedded examples, fetches images, generates model suggestions, publishes to a website, or silently replaces source.

Actual catalogue SW-17-04 Developer documentation, domain Software engineering and IT. SWO-0483 Docusaurus documentation generator is a named marketplace reference. DocStudio covers a bounded offline authored static documentation gallery, not Docusaurus itself, a Markdown compiler, build system, managed hosting, generated API extraction, or broad vendor parity.

## Installation and architecture
Python 3.10+ standard SQLite, JSON, ZIP; no packages, accounts, model, network or server. Extract to local directory; run `python -B package.py --verify` and `python -B test_docstudio.py`.
```
Pinned authored source (sections/pages/text/internal links)
        -> immutable SQLite source revision
        -> deterministic original GalleryRoute lexical search
        -> source-pinned manual layout with explicit exclusions
        -> check section coverage, page disposition, internal-link closure
        -> separate ready/hold review on exact layout pin
        -> static HTML gallery, search-index JSON, receipt and manifest
        -> byte-exact replay from retained DB/head
```
Historical GalleryRoute v0.1.0 deterministic lexical text cleanup is reused verbatim; no original example scripts, data, model weights/training, inference or third-party code used. Explicit section placement replaces prior automatic suggestion path. SQLite serializes mutations under independently retained expected-head comparison; replay recomputes source and layout data. Intended moderate local documents, not a distributed documentation service.

## Quickstart: fictional paper-fold documentation
From clean extraction in terminal (POSIX example):
```sh
DB=paper-docs.sqlite
python -B docstudio.py --db "$DB" init fixtures/source-v1.json --pin 45d9d95e00ed37a1c60ce18fbe20d7cabf6f26014c194a31b71fc12dcee4992b
# Copy exact printed head:
HEAD=REPLACE_WITH_PRINTED_HEAD
python -B docstudio.py --db "$DB" find "paper folding" --head "$HEAD"
python -B docstudio.py --db "$DB" layout fixtures/layout-held.json --pin e736153aa036ec30600580557bb334940f861fa51c8194af584860ec5a0d6227 --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
LAYOUT=REPLACE_WITH_DRAFT_SHA256
python -B docstudio.py --db "$DB" status --head "$HEAD"
python -B docstudio.py --db "$DB" review hold --layout-pin "$LAYOUT" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B docstudio.py --db "$DB" layout fixtures/layout-ready.json --pin d99b83609dacf460cd36c4e7916f9604fd6393f3e46a25cf50f359b1a0a6a5e5 --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
LAYOUT=REPLACE_WITH_NEW_DRAFT_SHA256
python -B docstudio.py --db "$DB" status --head "$HEAD"
python -B docstudio.py --db "$DB" review ready --layout-pin "$LAYOUT" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B docstudio.py --db "$DB" export paper-docs.zip --head "$HEAD"
python -B docstudio.py --db "$DB" verify paper-docs.zip --head "$HEAD"
```
The first layout excludes the tips reference even though its source example links to it. The layout is held rather than silently deleting the link. The second selects three pages in two sections, excludes one explicit draft, and has no unselected link targets. Ready requires a separate explicit review. Extract paper-docs.zip to an absent trusted local folder, then open index.html in your ordinary browser. Its links point only to included static page files, with a Contents back-link and authored related-page links. The body is literal plaintext displayed in preformatted HTML; HTML-like markup, code and examples are escaped and inert. No external resource is fetched.

For a second source version:
```sh
python -B docstudio.py --db "$DB" import fixtures/source-v2.json --pin d449cdef1583634ea1924d5f5ecbf0c2e0126a462810c16eda259f649da3de1f --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B docstudio.py --db "$DB" compare --head "$HEAD"
python -B docstudio.py --db "$DB" layout fixtures/layout-v2.json --pin c29e0a4c11918181af423b8694fe66180d61dd7b8b6a43a9565fe90a77ee9398 --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
LAYOUT=REPLACE_WITH_NEW_DRAFT_SHA256
python -B docstudio.py --db "$DB" review ready --layout-pin "$LAYOUT" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B docstudio.py --db "$DB" export paper-docs-v2.zip --head "$HEAD"
```
The second source changes example body, adds appendix, removes excluded draft, retains intro/tips. Prior layout and readiness are not carried forward. The previous ZIP requires its independently retained historical DB/head to verify later.

## Data contracts and config
Source UTF-8 JSON exactly schema/title/sections/pages. Schema galleryroute.docstudio.v1, max file 2 MB, 1–50 sections, 1–300 pages. IDs are lowercase ASCII letter-leading identifiers up to 64 chars; no slash/dot paths. Section fields exactly id/title. Page fields exactly id/title/summary/body/links. Titles printable nonblank ≤1,000, summary ≤2,000, body nonblank ≤12,000 chars (newlines and tabs permitted). links is a unique list of up to 50 literal local page IDs; self links rejected. Every source and layout ID is explicit and unique; duplicate keys or invalid input fields rejected. Body is plaintext, not executable code or interpreted HTML/Markdown; use safe authored fictional content only. Example:
```json
{"schema":"galleryroute.docstudio.v1","title":"Fictional guide","sections":[{"id":"intro","title":"Introduction"}],"pages":[{"id":"start","title":"Start here","summary":"A short exercise.","body":"First write a fictional example.","links":[]}]}
```
Layout UTF-8 exact JSON schema/source_sha256/sections/excluded. Sections is ordered array of objects section/pages; each must name an existing distinct section with a page-ID array. Excluded is a list of explicitly excluded page IDs, cannot overlap assignments. Existing valid but missing sections/pages/unselected link targets are retained as findings. For readiness all sections must be named, every page assigned once or explicitly excluded, at least one page selected, and every selected page link target also selected. Unknown target in source is a visible finding when selected; unknown IDs in layout are rejected. Circular local references are allowed, no page is fetched recursively.

## Native CLI
All commands: `docstudio.py --db PATH COMMAND`. Every non-init operation requires exact latest external `--head SHA256`.
- `init SOURCE --pin SHA256`: initialize absent DB with original source.
- `import SOURCE --pin SHA256 --head H`: append distinctly supplied source snapshot; clears previous layout and review, no old content silently reused.
- `status --head H`: exact source digest, section/page IDs/titles/links, current layout assignment order/exclusions/findings/review.
- `find QUERY --head H`: local original lexical token matching over current source titles/summary/body (including excluded drafts, so this is an author-only search). Order by unique token overlap then page ID; max 50. No model-ranked relevance or semantic inference.
- `layout LAYOUT --pin SHA256 --head H`: exact hand-authored section ordering and exclusion; returns head and draft_sha256. New layout always clears review.
- `review ready|hold --layout-pin SHA256 --head H`: one explicit local decision per latest layout; ready requires complete closure. Does not authenticate human reviewer authority.
- `compare --head H`: compares most recent two source versions, added/removed/changed/unchanged page object digests and section changes, not a textual difference engine.
- `export ABSENT_ZIP --head H`: ready complete layout only, writes static exact gallery.
- `verify ZIP --head H`: exact read-only report rebuild, no overwrite.
Successful commands JSON plus credit and exit 0. Invalid input, wrong pin, stale revision, unready export or changed packet exit 2 and diagnostic stderr. Incomplete layout itself is valid review evidence, not a command failure.

## Outputs and persistence
ZIP includes index.html, pages/<id>.html for only assigned pages, search-index.json with selected page IDs/section/title/summary/token terms, receipt.json with source/head/layout/draft hashes, ordered sections, excluded IDs and exact selected page object hashes; SHA256SUMS covers all other entries. The search-index is interoperable metadata, not a browser JavaScript search widget. The author CLI find command queries source. No unselected page bodies or terms in the exported gallery; excluded IDs remain in the audit receipt. Selected authored text and terms are deliberately included; only share rights-cleared material. The original source JSON and ledger are not shipped in the gallery output. Static HTML links are relative to the local package. No code executed, browser launch or publishing.

The DB retains full exact source snapshots and explicit layout/review history; POSIX init mode 0600 requested. Protect local data and independent head receipt; copy only consistent backup with all writers exited, or use SQLite backup API. Chain verification detects edits/truncation relative to trusted retained head, not an attacker controlling both. No automatic migration, external signatures/authentication or repair. Replay costs grow with revisions; for large collections start separate workspaces rather than use as hosted service.

## Troubleshooting
Wrong pin: compare intended untouched input to saved exact digest. Stale head: recover latest successful command receipt; do not invent/reset. Layout holds link target: explicitly include its target in valid section or change the authored source in a new pinned version and review again. Missing section/page: decide all explicit assignments/exclusions. Wrong layout pin: get latest status; readiness cannot transfer. Occupied output: choose a fresh absent ZIP. If storage fails partway through writing, abandon incomplete output and create a fresh one after verification. Edited/truncated DB: restore a separately trusted consistent pinned backup; no automatic repair. Gallery has no external images/scripts or Markdown rendering by design.

## Qualification and rights
Five fresh native subprocess tests cover held-to-ready layout, core local search, changed source revision and re-review, exact static HTML link closure (9 and 12 links in two editions checked using HTML parser), escaping of authored HTML-like markup, absent excluded content, safe local IDs and no external links, malformed/duplicate layout/source, omitted sections/pages, stale and simultaneous competing writes, changed/deleted ledger, no overwrite and exact packet replay. Independent reference evaluates all 15 nonempty subsets of four authored pages for link closure. No browser device claim; actual HTML parsed natively. Fictional paper-fold material only; no third-party code or model execution. Historical GalleryRoute v0.1.0 remains unchanged; this new defined local DocStudio workflow starts at v0.1.0. See PROVENANCE.md and bundled licenses.
