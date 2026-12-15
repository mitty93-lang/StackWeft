# WindowDwell v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Minimize ordered batch padding while keeping every window active for a minimum run length.

Supply [minimum run, rows]. Each row is a unique positive window size followed by nonnegative integer padding counts for successive workloads. All rows must cover the same nonempty sequence. The positive integer minimum applies to every run including the last. Return [total padding, changes, route] or [] if impossible. Minimize these fields in order, using lexicographic route order for ties. Dynamic programming keeps the best prefix for each last window and run length, capping length at the minimum since longer runs have identical future options. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[2, [[1, 0, 0, 5, 0], [2, 5, 5, 0, 2]]]`

Expected JSON output is `[2, 1, [1, 1, 2, 2]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
