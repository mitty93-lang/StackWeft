# SPDX-License-Identifier: MIT
import json
import sys


def solve(data):
    if type(data) is not list or len(data) != 2:
        raise ValueError()
    rows, matrix = data
    if type(rows) is not list or not rows or type(matrix) is not list or len(matrix) != len(rows):
        raise ValueError()
    seen = set()
    for index, row in enumerate(rows):
        if type(row) is not list or len(row) < 2 or len(row) != len(rows[0]):
            raise ValueError()
        if any(type(x) is not int or x < 0 for x in row):
            raise ValueError()
        if not row[0] or row[0] in seen:
            raise ValueError()
        seen.add(row[0])
        edges = matrix[index]
        if type(edges) is not list or len(edges) != len(rows) or edges[index] != 0:
            raise ValueError()
        if any(x is not None and (type(x) is not int or x < 0) for x in edges):
            raise ValueError()
    states = [(row[1], [row[0]]) for row in rows]
    for step in range(2, len(rows[0])):
        following = []
        for target, row in enumerate(rows):
            cost, route = min((value + matrix[source][target], prefix)
                              for source, (value, prefix) in enumerate(states)
                              if matrix[source][target] is not None)
            following.append((cost + row[step], route + [row[0]]))
        states = following
    return list(min(states))


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
