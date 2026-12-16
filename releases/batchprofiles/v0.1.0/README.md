# BatchProfiles v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Minimize wasted slots and dispatch cost across fixed rectangular inference profiles.

Input [nonnegative integer dispatch fee, nonempty list of [rows, width], sequence lengths]. All dimensions and lengths are positive integers. Reordering is allowed. Output [cost, batches] where each batch is [zero-based profile index, original item indices]. Return [] when impossible. Unused rows also cost their full width. The objective is total allocated area plus fees minus actual lengths. Ties prefer fewer batches, earlier last cuts, then lower profile indices.

Proof. Sort used rectangles widest first. Their slots can receive inputs in descending length order by exchanging any inversion while preserving fit. Empty slots can move to the end of each rectangle. Thus contiguous groups in sorted order suffice. For a fixed final rectangle taking its longest fitting suffix is optimal because deleting items cannot increase the preceding allocation cost or minimum count at equal cost. Binary search finds that suffix. Runtime O(n p log(n+1)) for p profiles. Use only for independently reorderable requests. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, [[2, 5], [1, 2]], [2, 4, 5]]`

Expected JSON output is `[3, [[0, [2, 1]], [1, [0]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
