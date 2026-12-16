# SPDX-License-Identifier: MIT
import json
import sys


def solve(rows):
    if type(rows) is not list or not rows:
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
    states = {(w, 0): (values[0], [w]) for w, values in costs.items()}
    for i in range(1, len(rows[0]) - 1):
        following = {}
        for (previous, used), (total, route) in states.items():
            for w, values in costs.items():
                key = (w, used + (w != previous))
                candidate = (total + values[i], route + [w])
                if key not in following or candidate < following[key]:
                    following[key] = candidate
        states = following
    best = {}
    for (_, changes), candidate in states.items():
        if changes not in best or candidate < best[changes]:
            best[changes] = candidate
    frontier = []
    for changes in sorted(best):
        padding, route = best[changes]
        if not frontier or padding < frontier[-1][1]:
            frontier.append([changes, padding, route])
    return frontier


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
