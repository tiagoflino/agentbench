#!/usr/bin/env python3
import bisect
import json
import sys


def main():
    iv = []
    with open(sys.argv[1]) as f:
        for line in f:
            if line.strip():
                d = json.loads(line)
                iv.append((d["s"], d["e"], d["w"]))
    iv.sort(key=lambda x: x[1])
    ends = [e for _, e, _ in iv]
    dp = [0] * (len(iv) + 1)
    for i, (s, _, wt) in enumerate(iv, 1):
        j = bisect.bisect_right(ends, s, 0, i - 1)
        dp[i] = max(dp[i - 1], dp[j] + wt)
    print(dp[-1])


main()
