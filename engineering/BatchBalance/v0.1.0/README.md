# BatchBalance v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Input [padded token budget, sequence lengths]. Group original zero-based indices by descending length. Returns batches and total padding tokens.

Python 3.10+ standard library. PowerShell example from this folder

    '[10, [4, 5, 2]]' | python main.py
    python test.py

Expected JSON output

    [[[1, 0], [2]], 1]

See cases.json for input/output pairs. A null expected result means invalid input and exit code 1. Offline engineering candidate for StackWeft.
