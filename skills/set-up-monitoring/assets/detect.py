#!/usr/bin/env python3
"""Compare the newest reading with its normal range. No model involved.

  fetch.sh | python3 detect.py bands.yaml

Reads "timestamp,value" lines, oldest first. Prints one JSON object.
"""
import json
import statistics
import sys

RECENT = 8  # kept out of the baseline, so a problem can't hide by raising its own average


def detect(values, config):
    """Return (tier, reason, details) for the newest value."""
    baseline = values[:-RECENT][-config["baseline_readings"]:]
    if len(baseline) < max(2, config["minimum_readings"]):
        return 0, "not enough history", {}

    mean = statistics.fmean(baseline)
    sigma = max(statistics.stdev(baseline), config["sigma_floor"])
    sign = -1 if config["direction"] == "down" else 1
    distances = [sign * (value - mean) / sigma for value in values[-RECENT:]]
    latest = distances[-1]
    details = {"value": values[-1], "mean": round(mean, 4), "sigma": round(sigma, 4), "distance": round(latest, 2)}

    if latest >= 3:
        return 3, "3 sigma or more from normal", details
    if latest >= 2:
        return 2, "2 sigma or more from normal", details
    if sum(distance > 1 for distance in distances[-5:]) >= 4:
        return 2, "drift: 4 of the last 5 readings beyond 1 sigma", details
    if all(distance > 0 for distance in distances):
        return 2, f"drift: {RECENT} readings in a row on the bad side of normal", details
    if latest >= 1:
        return 1, "1 sigma or more from normal", details
    return 0, "normal", details


def main():
    import yaml  # pip install pyyaml

    with open(sys.argv[1], encoding="utf-8") as file:
        config = yaml.safe_load(file)
    values = [float(line.rsplit(",", 1)[1]) for line in sys.stdin if line.strip()]
    if not values:
        sys.exit("No readings received")  # a silent metric is a problem too
    tier, reason, details = detect(values, config)
    action = config["tiers"].get(tier, "none")
    print(json.dumps({"metric": config["metric"], "tier": tier, "action": action, "reason": reason, **details}))


if __name__ == "__main__":
    main()
