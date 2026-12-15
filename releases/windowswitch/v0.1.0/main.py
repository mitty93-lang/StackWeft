# SPDX-License-Identifier: MIT
import json
import sys


def solve(data):
    if type(data) is not list or len(data) != 2:
        raise ValueError()
    penalty, rows = data
    if type(penalty) is not int or penalty < 0 or type(rows) is not list or not rows:
        raise ValueError()
    costs = {}
    for row in rows:
        if type(row) is not list or len(row) < 2 or len(row) != len(rows[0]):
            raise ValueError()
        if any(type(x) is not int or x < 0 for x in row):
            raise ValueError()
        if not row[0] or row[0] in costs:
            raise ValueError()
        costs[row[0]] = row[1:]
    states = {w: (values[0], [w]) for w, values in costs.items()}
    for index in range(1, len(rows[0]) - 1):
        following = {}
        cheapest, route = min(states.values())
        for w, values in costs.items():
            cost, prefix = min(states[w], (cheapest + penalty, route))
            following[w] = (cost + values[index], prefix + [w])
        states = following
    return list(min(states.values()))


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
