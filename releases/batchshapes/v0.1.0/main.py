# SPDX-License-Identifier: MIT
import json
import sys


def solve(data):
    if type(data) is not list or len(data) != 5:
        raise ValueError()
    limit, tokens, overhead, shapes, lengths = data
    if any(type(v) is not int or v < 0 for v in (limit, tokens, overhead)):
        raise ValueError()
    from bisect import bisect_left
    if type(shapes) is not list or not shapes or any(type(x) is not int or x < 1 for x in shapes):
        raise ValueError()
    shapes = sorted(set(shapes))
    if not limit or not tokens or type(lengths) is not list:
        raise ValueError()
    if any(type(x) is not int or x <= 0 for x in lengths):
        raise ValueError()
    best = [(0, 0, 0)]
    for end in range(1, len(lengths)+1):
        longest = used = 0
        winner = None
        for start in range(end-1, max(0,end-limit)-1, -1):
            longest = max(longest, lengths[start])
            used += lengths[start]
            index = bisect_left(shapes, longest)
            if index == len(shapes):
                break
            aligned = shapes[index]
            padded = aligned * (end-start)
            if padded > tokens:
                break
            cost, count, _ = best[start]
            candidate = (cost + padded - used + overhead, count+1, start)
            if winner is None or candidate < winner:
                winner = candidate
        if winner is None:
            return []
        best.append(winner)
    cuts = []
    end = len(lengths)
    while end:
        cuts.append([end, shapes[bisect_left(shapes, max(lengths[best[end][2]:end]))]])
        end = best[end][2]
    return [best[-1][0], cuts[::-1]]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
