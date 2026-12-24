# StackWeft FoldFence v0.1.0

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Catalogue tool SW-04-02, Data deduplication.

## About

FoldFence helps data and machine-learning teams catch exact feature duplicates before using a tabular dataset for evaluation. It finds identical feature keys that cross training and test splits or carry incompatible labels. It then emits a clean CSV of retained rows and a separate JSON report identifying every quarantined group by row number rather than exposing feature values. Use it to deduplicate an import or verify that an existing split did not scatter exact matches across folds.

## Quick start

Extract the package and use Python 3.10 or newer:

```sh
python foldfence.py fixtures/wine-excerpt.csv --delimiter ';' --all-features --label quality --split demo_fold
python foldfence.py fixtures/wine-excerpt.csv --delimiter ';' --all-features --label quality --split demo_fold --format csv > clean.csv
python -m unittest discover -v
```

The excerpt has four real measured rows. FoldFence quarantines the two matching feature rows assigned to different folds and retains two rows in their original order. The JSON lists matching source row indices 1 and 3, counting data records after the header.

## Choose the key

Use `--all-features` for all columns except the optional label and split, or repeat `--key 'column name'` to select identifiers or defensible comparison features. Add `--label name` to quarantine exact keys with different declared labels; add `--split name` to quarantine exact keys across independently assigned folds. When a duplicate key shares the same declared target and fold, only the first row is retained. Without label or fold selections, those dimensions are not audited.

Matching uses exact decoded cell text. It does not round numerics, infer semantic similarity, fix typos, merge groups, assign a new split, or choose which label is correct. Inspect your key choices: selecting only one feature can group observations that are otherwise different. CSV output includes original retained values; treat any imported source cells appropriately before opening a file in a spreadsheet. The tool uses a temporary local SQLite database containing supplied values; run in an approved local environment for sensitive data.

Exit 0 means the chosen output was generated. Exit 2 reports malformed input, schema problems, or processing failures. Exit 3 with `--require-no-quarantine` means output was generated and at least one group needs review. The maximum input is 128 MiB, 1,000,000 rows, 256 columns, and 128 KiB per field. Exact matching requires a complete export; do not independently chunk an audit if matching rows can cross chunks.

## Measured qualification

[UCI Wine Quality measurements](DATA-PROVENANCE.md): the full red-wine set has 1,599 rows and 220 exact duplicate feature-key groups. Without folds the tool retains 1,359 rows and removes 240 identical redundant rows. An explicitly derived alternating fold assignment intentionally exposes the leakage failure mode: 132 groups cross the fold boundary, and 282 rows are quarantined. That is a qualification example, not a claim that UCI provided those folds. Reproduce by running `python qualify_wine.py /path/to/wine+quality.zip`; the command checks the original source checksum. See the machine-readable receipt in `qualification-results.json`.
