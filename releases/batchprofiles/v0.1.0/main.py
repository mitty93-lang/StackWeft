# SPDX-License-Identifier: MIT
import json
import sys


def solve(data):
    if type(data) is not list or len(data) != 3:
        raise ValueError()
    fee, profiles, lengths = data
    if type(fee) is not int or fee < 0 or type(profiles) is not list or not profiles:
        raise ValueError()
    if type(lengths) is not list or any(type(x) is not int or x < 1 for x in lengths):
        raise ValueError()
    for p in profiles:
        if type(p) is not list or len(p) != 2 or any(type(x) is not int or x < 1 for x in p):
            raise ValueError()
    order = sorted(range(len(lengths)), key=lambda i: -lengths[i])
    best = [(0, 0, 0, 0)]
    for end in range(1, len(order)+1):
        options = []
        for index, (rows, width) in enumerate(profiles):
            start = max(0, end-rows)
            # Find the longest fitting suffix in descending order.
            lo, hi = start, end
            while lo < hi:
                mid = (lo + hi)//2
                if lengths[order[mid]] > width:
                    lo = mid+1
                else:
                    hi = mid
            if lo < end:
                cost, count, _, _ = best[lo]
                options.append((cost+rows*width+fee, count+1, lo, index))
        if not options:
            return []
        best.append(min(options))
    plan = []
    end = len(order)
    while end:
        _, _, start, index = best[end]
        plan.append([index, order[start:end]])
        end = start
    return [best[-1][0]-sum(lengths), plan[::-1]]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
