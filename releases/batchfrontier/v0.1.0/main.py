# SPDX-License-Identifier: MIT
import json
import sys


def solve(data):
    if type(data) is not list or len(data) != 3:
        raise ValueError()
    limit, profiles, lengths = data
    if type(limit) is not int or limit < 0:
        raise ValueError()
    if type(profiles) is not list or not profiles:
        raise ValueError()
    if type(lengths) is not list or any(type(x) is not int or x < 1 for x in lengths):
        raise ValueError()
    for p in profiles:
        if type(p) is not list or len(p) != 3 or any(type(x) is not int or x < 1 for x in p):
            raise ValueError()
    order = sorted(range(len(lengths)), key=lambda i: -lengths[i])
    from bisect import bisect_left
    negatives = [-lengths[i] for i in order]
    choices = [(rows, bisect_left(negatives, -width), price)
               for rows, width, price in profiles]
    layers = [[(0, 0, 0, 0)] + [None]*len(order)]
    for _ in range(min(limit, len(order))):
        previous = layers[-1]
        current = [(0, 0, 0, 0)]
        for end in range(1, len(order)+1):
            options = []
            for index, (rows, first, price) in enumerate(choices):
                start = max(first, end-rows)
                if start < end and previous[start] is not None:
                    cost, count, _, _ = previous[start]
                    options.append((cost+price, count+1, start, index))
            current.append(min(options) if options else None)
        if current == previous:
            break
        layers.append(current)
    frontier = []
    for calls, layer in enumerate(layers):
        if layer[-1] is None:
            continue
        cost = layer[-1][0]
        if frontier and cost >= frontier[-1][1]:
            continue
        plan = []
        end = len(order)
        for j in range(calls, 0, -1):
            if not end:
                break
            _, _, start, index = layers[j][end]
            plan.append([index, order[start:end]])
            end = start
        frontier.append([calls, cost, plan[::-1]])
    return frontier


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
