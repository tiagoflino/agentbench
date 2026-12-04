import csv
import sys


def top_customers(path, limit=10):
    totals = {}
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            totals[row["customer"]] = totals.get(row["customer"], 0) + int(row["cents"])
    return sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]


def main():
    for name, total in top_customers(sys.argv[1]):
        print(f"{name},{total}")


if __name__ == "__main__":
    main()
