# AnchorAccess v0.1.0

Catch common static HTML accessibility regressions before publishing a website. AnchorAccess checks programmatic label/name candidates, missing image alt attributes, same-document fragment targets and accessibility-related ID references without loading a browser, executing scripts or sending a page anywhere.

```sh
python anchoraccess.py audit path/to/page.html --gate
python anchoraccess.py audit path/to/approved.html > baseline.json
python anchoraccess.py compare baseline.json path/to/new.html --gate
```

Exit 0 passes, 1 reports findings in audit or new findings in compare, and 2 rejects invalid inputs. Reports include source SHA-256, finding counts, line numbers, target identity, actionable rule IDs and exact before/after digests. The comparison uses a multiset so repeated issues are counted while harmless line shifts do not appear as regressions. Give distinct elements durable IDs when tracking their exact identity across site revisions. Use Python 3.10 or newer; input must be UTF-8.

StackWeft SW-28-05, [Pa11y](https://pa11y.org/) SWO-0494, static HTML accessibility-checking and regression-gate subset. AnchorAccess does not execute scripts, compute browser accessibility trees or certify WCAG. CSS visibility, dynamic DOM, end-to-end keyboard, alternative-text quality and screen reader usability remain separate checks. Resolve findings, then test the rendered page.

[Independent benchmark and reference sources](PROVENANCE.md) · [Rule explanations](RULES.md)
