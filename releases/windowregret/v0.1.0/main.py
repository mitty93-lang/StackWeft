# SPDX-License-Identifier: MIT
import json
import sys


def solve(rows):
    if type(rows) is not list or not rows:
        raise ValueError()
    windows = set()
    for row in rows:
        if type(row) is not list or len(row) < 2 or len(row) != len(rows[0]):
            raise ValueError()
        if any(type(x) is not int or x < 0 for x in row):
            raise ValueError()
        if not row[0] or row[0] in windows:
            raise ValueError()
        windows.add(row[0])
    best = [min(column) for column in zip(*rows)][1:]
    def score(row):
        regret = max(x - low for x, low in zip(row[1:], best))
        return regret, row[0]
    regret, window = min(map(score, rows))
    return [window, regret]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
