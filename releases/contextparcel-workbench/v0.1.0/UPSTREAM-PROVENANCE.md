[U.S. Social Security Administration national baby-name data](https://www.ssa.gov/oact/babynames/limits.html). Public annual aggregate source records; the example pools the source categories where published and releases 10 names × 5 years of derived aggregates. A missing or suppressed source cell is not estimated as an observation. No individual records are used. Government source credited; original software and fitted artifact MIT.

    curl -fL https://www.ssa.gov/oact/babynames/names.zip -o original.zip
    sha256sum original.zip
    python contextparcel.py train original.zip replay
    diff -r verified-run replay

Source snapshot SHA-256 cd78e975ed7bb358e018dd62fbe14ced89295e9581c49172ca4eedcb011b3724. A revised live ZIP is not this pinned source.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
