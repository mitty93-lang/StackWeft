# SPDX-License-Identifier: MIT
import json
import sys


from itertools import combinations


def solve(rows):
    if type(rows) is not list or len(rows) < 2:
        raise ValueError()
    costs = {}
    for row in rows:
        if type(row) is not list or len(row) < 2 or len(row) != len(rows[0]):
            raise ValueError()
        if any(type(x) is not int or x < 0 for x in row):
            raise ValueError()
        if row[0] == 0 or row[0] in costs:
            raise ValueError()
        costs[row[0]] = row[1:]
    baseline = [min(column) for column in zip(*costs.values())]

    def regret(pair):
        a, b = pair
        return max(min(x, y) - low for x, y, low in zip(costs[a], costs[b], baseline))

    a, b = min(combinations(sorted(costs), 2), key=regret)
    routes = [a if x <= y else b for x, y in zip(costs[a], costs[b])]
    return [[a, b], regret((a, b)), routes]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
