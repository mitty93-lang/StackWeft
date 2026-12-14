[Forest Type Mapping](https://archive.ics.uci.edu/dataset/333/forest%2Btype%2Bmapping), UCI Machine Learning Repository, credited to Brian Johnson and the remote-sensing data creators, CC BY 4.0. The normalized JSON example contains original ASTER feature values from eight fixed held-out rows; no raw operational imagery or private data. Original code and fitted parameters MIT; original source credit and CC BY fixture rights remain intact.

    curl -fL 'https://archive.ics.uci.edu/static/public/333/forest%2Btype%2Bmapping.zip' -o original.zip
    sha256sum original.zip
    python gatespool.py train original.zip replay
    diff -r verified-run replay
    python gatespool.py extract original.zip forest-archive --limit 8 > examples.json

The expanded extract command emits genuine official testing vectors. A policy with adequate distinct-request count is needed to replay all 325. Source SHA-256 5859642d8f5b5ad6e423a898eff252171fb9d8559db9a647ea5a203da8537280. Both source member digests are in the evaluation.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
