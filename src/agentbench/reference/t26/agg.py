#!/usr/bin/env python3
import heapq
import json
import sys


def main():
    path = sys.argv[1]
    users = set()
    total = 0
    top = []
    heap = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            user = row["user"]
            score = int(row["score"])
            users.add(user)
            total += score
            heapq.heappush(heap, (score, user))
            if len(heap) > 50:
                heapq.heappop(heap)
    top = sorted([(s, u) for s, u in heap], key=lambda x: (-x[0], x[1]))
    out = {"top50": [f"{u},{s}" for s, u in top], "users": len(users), "sum": total}
    print(json.dumps(out, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
