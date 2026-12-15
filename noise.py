"""Compare local alert exports and find high-volume alert rules."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

MAX_LINES = 100_000
MAX_LINE = 8192
MAX_BYTES = 16 * 1024 * 1024


def field(row, name):
    value = row.get(name)
    if not isinstance(value, str) or not 1 <= len(value) <= 100 or not value.strip() or not value.isprintable():
        raise ValueError("invalid label")
    return value.strip()


def read(path):
    counts = Counter()
    total_bytes = 0
    with path.open("rb") as f:
        for index in range(1, MAX_LINES + 2):
            raw = f.readline(MAX_LINE + 1)
            if not raw:
                break
            total_bytes += len(raw)
            if len(raw) > MAX_LINE or total_bytes > MAX_BYTES or index > MAX_LINES:
                raise ValueError("input exceeds 100,000 lines, 8 KiB per line, or 16 MiB total")
            if not raw.strip():
                continue
            try:
                obj = json.loads(raw.decode("utf-8"))
                if not isinstance(obj, dict):
                    raise ValueError
                key = (field(obj, "service"), field(obj, "rule"))
            except (ValueError, RecursionError):
                raise ValueError(f"line {index}: expected service and rule labels") from None
            counts[key] += 1
    return counts


def report(before, after, before_hours, after_hours):
    rows = []
    for service, rule in before.keys() | after.keys():
        n, m = before[service, rule], after[service, rule]
        rate_a, rate_b = n / before_hours, m / after_hours
        rows.append({"service": service, "rule": rule, "before_count": n, "after_count": m,
                     "before_per_hour": round(rate_a, 4), "after_per_hour": round(rate_b, 4),
                     "change_per_hour": round(rate_b - rate_a, 4),
                     "state": "new_in_after" if not n else "absent_in_after" if not m else "observed_in_both"})
    rows.sort(key=lambda row: (-row["before_count"], -row["after_count"], row["service"], row["rule"]))
    n, m = sum(before.values()), sum(after.values())
    return {"before_hours": before_hours, "after_hours": after_hours, "before_count": n, "after_count": m,
            "before_per_hour": round(n / before_hours, 4), "after_per_hour": round(m / after_hours, 4),
            "change_per_hour": round(m / after_hours - n / before_hours, 4), "rules": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--before", required=True, type=Path)
    p.add_argument("--after", required=True, type=Path)
    p.add_argument("--before-hours", required=True, type=float)
    p.add_argument("--after-hours", required=True, type=float)
    p.add_argument("--limit", type=int, default=10, help="maximum rule rows in text mode")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    try:
        if not all(.01 <= x <= 100000 for x in (a.before_hours, a.after_hours)) or not 1 <= a.limit <= 1000:
            raise ValueError("hours must be 0.01–100000; limit must be 1–1000")
        inputs = []
        for name, path in [("before", a.before), ("after", a.after)]:
            try:
                inputs.append(read(path))
            except (OSError, ValueError) as exc:
                raise ValueError(f"{name}: {exc}") from None
        result = report(*inputs, a.before_hours, a.after_hours)
    except ValueError as exc:
        print(f"Cannot report alert volume: {exc}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"All alerts/hour: {result['before_per_hour']:g} before, {result['after_per_hour']:g} after "
              f"({result['change_per_hour']:+g} change).")
        for row in result["rules"][:a.limit]:
            print(f"{row['service']} / {row['rule']}: {row['before_count']} → {row['after_count']} events; "
                  f"{row['before_per_hour']:g} → {row['after_per_hour']:g} per hour ({row['state']}).")
        if len(result["rules"]) > a.limit:
            print(f"Showing {a.limit} of {len(result['rules'])} rules; use --json for all.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
