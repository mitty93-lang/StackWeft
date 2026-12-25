# CoverTiles Classroom Studio v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Purpose and intended users

An offline elementary set-arithmetic exercise builder for teachers and learners. It compares two authored rectangle unions on a small invented matrix of named colored and blank tiles. Learn why overlapping rectangles are counted once, how a set can change while total size stays similar, and why membership is independent of tile color. It is strictly dimensionless finite set arithmetic. No document, raster, PDF, picture, actual data, redaction, data anonymization, operational security or privacy tool; no advice on covering real information. The original canonical PaperVeil SW-14-04 supplies only an exact ordinary interval-union fragment, not any document functionality. This edition is not a product-parity or security capability claim.

## Install and quickstart

Python 3.10+ standard library; local writable extraction. Windows use py -3. No account, dependency, network or model.

    python -B studio.py review examples/lesson.json
    python -B studio.py build examples/lesson.json lesson.zip
    python -B studio.py verify examples/lesson.json lesson.zip

Open worksheet.txt separately in a plain-text editor for learners, then answer-key.txt and report.json for teachers. The example is a three-row, four-column fictional color matrix, with overlapping before rectangles and a different after union. It yields 3 shared, 4 before-only, 4 after-only and 1 neither cell (union 11); the 3 shared include 2 blank and 1 nonblank tile. It illustrates shared cells, before-only, after-only, neither and the number of blank/nonblank members in each category. No actual printing or rendering is performed.

## Authoring

JSON exact fields title, tiles, before, after. Title trimmed printable 1–100 characters. tiles is rectangular 1–8 rows by 1–8 columns, each value one of red, blue, green, yellow, blank. before and after each list 0–16 integer rectangles [left,top,right,bottom], zero-based, left/top inclusive and right/bottom exclusive. Bounds must be inside the toy grid and nonempty; Boolean is not integer. Repeated and overlapping rectangles are allowed and count once. Empty set is valid. Input ≤16KB, strict JSON with duplicate and unknown fields rejected. No images or real files accepted as grid content; only the fictional named tokens.

## Method and architecture

Authored finite tile grid and rectangle coordinates → exact selected source-excerpt pin → ordinary row-interval union → finite coordinate sets → disjoint four-way membership partition and counts → plain-text worksheet and answer key → pinned ZIP replay. Rows are merged by the exact original four-line sorted interval fragment and then expanded to a finite set of at most64 coordinates. The original raster loop and unrelated program are absent. shared=A∩B, before-only=A−B, after-only=B−A, neither=U−(A∪B). Counts of these four disjoint sets sum to the number of tile cells. The union count is shared+before-only+after-only. Blank vs nonblank counts are literal category counts, not changed physical objects. Original values are never changed. Every part includes exact coordinate pairs in row-major order; report includes status grid.

## CLI and outputs

review SOURCE prints exact JSON; build SOURCE OUTPUT writes new exclusive local ZIP; verify SOURCE PACKET regenerates full bytes from exact source and checks equality read-only. Files: source.json unchanged original input, report.json (memberships, counts, coordinate witnesses), worksheet.txt and answer-key.txt plain textual data, manifest.json with payload hashes. No scripts or external links emitted by the product; any authored title is literal text. Output and packet paths must be regular local, fresh output required, existing source stays unchanged. No database, service, external operations or automatic publication. Make a new source/output for revisions, keeping independent trusted prior source. Exit 0 successful, exit2 held malformed JSON, wrong bounds, invalid color, occupied output, nonregular source or replay mismatch; select a fresh writable output to recover. Hashes identify exact bytes, not authentication.

## Reproducible tests and source

    sha256sum -c SHA256SUMS
    python -OB -m unittest -v
    python -OB package.py rebuilt.zip

Native local CLI and deterministic build, strict malformed controls, root manifest omission and exact-byte symlink rejection, and 1,296 independent literal union references. Original PaperVeil v0.1.0 remains unchanged; only the elementary interval merge fragment is preserved with original MIT license, no parent operational code/fixtures/media. Canonical first-party attribution license for new work. See PROVENANCE.md. Private candidate.
