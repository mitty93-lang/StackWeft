# AnchorAccess Portfolio Desk v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC · StackWeft

SW-28-05 Accessibility auditing. A local multi-page editorial release-review workbench for website/document authors and accessibility reviewers, grounded in the exact original AnchorAccess scanner. The predecessor audits one static HTML document or compares a single saved report. Portfolio Desk accepts a declared inventory of local before/after documents and source pins, audits each with the original native scanner, compares exact finding multiplicities per page, identifies new/removed pages separately, produces a literal printable review packet and verifies its deterministic reconstruction. A removed page is never counted as a remediation. The objective is static accessibility review of selected HTML only, not a browser accessibility tree or standards certification.

## Installation and quickstart

Python 3.10+ standard library, a writable local folder with hard links. No network calls, account, server, model, script execution or website fetch. The example creates five fictional HTML page pairs/states, including a resolved pair, a retained issue plus new issue, new page, removed page and unchanged bytes.

    python -B demo.py example-run

Outputs example-run/before, example-run/after, request.json, and portfolio.zip. Expected review totals: before4, after4, introduced3, resolved2, retained1, removed findings1, new page1 and removed page1. Both conservation identities hold. Example uses inert authored HTML, not actual public content.

## Your local portfolio

Prepare two trusted local folders containing explicitly chosen HTML pages (no recursive discovery). Request JSON shape:

    {"title":"Publication draft review","pages":[{"path":"intro.html","before_sha256":"<64 lowercase hex>","after_sha256":"<64 lowercase hex>"}]}

Use exact SHA-256 for each present file; null for the explicit absent side of a new or retired page, never null both. The declared absent file must not exist on that side. Use paths relative to both roots with ASCII alphanumeric, hyphen, underscore and internal periods; nested folders supported; .htm/.html suffix lowercase. Exact aliases differing only in case reject. Regular files only and no linked selected path components within either root. Keep caller's trusted roots local. An undeclared file is not reviewed or asserted absent; the tool checks only selected documents. 1–40 paths, each ≤4 MB and combined ≤32 MB; original native max depth/nodes. Title 1–100 trimmed printable characters. Reject unexpected/duplicate JSON keys, malformed pins, stale input and unsupported shapes. The original static scanner detects seven rule families (see upstream/RULES.md), never loads external references or executes HTML.

    python -B portfolio.py preview example-run/before example-run/after example-run/request.json
    python -B portfolio.py export example-run/before example-run/after example-run/request.json CONFIRMATION reviewed.zip
    python -B portfolio.py verify example-run/before example-run/after example-run/request.json reviewed.zip

Replace CONFIRMATION with digest returned by preview. Inspect all changes before explicit export; output must be absent, no overwrite. Verification rebuilds exact archive bytes from current pinned source and request; a changed page or request fails. Recover after a corrected page by recording its new digest in a new request and creating a fresh review packet. Prior artifacts remain unchanged. No automatic remediation, actual publication, printing, or authority inferred.

## Output and interpretation

portfolio.json schema anchoraccess.portfolio.v1 includes selected pages, before/after SHA, status, counts, introduced/resolved rule/node/detail multiplicities, retained occurrence counts and summary. review.html is literal escaped static report with accessible semantic table and headings, no active content/resources. SHA256SUMS pins both output members. Status new_findings vs no_new_findings is candidate review status only; no_new_findings does not mean no existing findings, or WCAG compliance. Removed page findings remain distinct; new-page findings count as introduced. For matched pages the original rule multiset ignores line only changes. Different pages never cancel one another. Both before/after totals conserve across resolved/introduced/retained/removed buckets. Source raw HTML is not included, but rule metadata may repeat selected IDs, names, or reference attributes; inspect for sensitivity before exporting. Restrict local files/packet access. Exit 0 successful operation even when new candidates are reported; exit 2 held/invalid. No real browser, dynamic DOM, screen-reader, keyboard, CSS or complete accessibility certification.

## Genuine published educational benchmark

The upstream provenance refers to W3C's original educational Before and After Demonstration survey pages, exact SHA pins in PROVENANCE.md. Pages are not distributed here. If independently obtained and permitted, run:

    python -B demo.py w3c-run /local/exact-before-survey.html /local/exact-after-survey.html

This verifies both original exact pins before processing, combines the reference pair with the five fictional page states and replays the actual native source; expected before45, after4, introduced3, resolved43, retained1, removed findings1. No site access from the program. W3C rights apply.

## Reproduce and support

    sha256sum -c SHA256SUMS
    python -B -m unittest -v
    python -OB -m unittest -v
    python -OB package.py rebuilt.zip

Tests cover the five literal independent page states, per-page multiplicity, reverse direction, ordering, absent/pin/alias/traversal/symlink/boolean holds, stale and occupied output, literal HTML, altered replay, strict manifest omission/nonregular and deterministic archives. Source hash, original licensing, original subset and catalogue row recorded in PROVENANCE.md. Requires compatible compression implementation for exact rebuilt bytes. W3C reference pair demonstrated separately because its original HTML is not redistributed. No claims of Pa11y equivalence, actual site publication, browser operation, or physical/automated accessibility verification.
