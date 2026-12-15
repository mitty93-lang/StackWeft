# SPDX-License-Identifier: MIT
import json
import sys


def solve(data):
    if type(data) is not list or len(data) != 2:
        raise ValueError()
    minimum, rows = data
    if type(minimum) is not int or minimum < 1 or type(rows) is not list or not rows:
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
    if minimum > len(rows[0]) - 1:
        return []
    states = {(w, 1): (values[0], 0, [w]) for w, values in costs.items()}
    for i in range(1, len(rows[0]) - 1):
        following = {}
        for (previous, length), (total, changes, route) in states.items():
            for w, values in costs.items():
                if w != previous and length < minimum:
                    continue
                run = 1 if w != previous else min(length + 1, minimum)
                key = (w, run)
                candidate = (total + values[i], changes + (w != previous), route + [w])
                if key not in following or candidate < following[key]:
                    following[key] = candidate
        states = following
    return list(min(value for (_, length), value in states.items() if length == minimum))


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
