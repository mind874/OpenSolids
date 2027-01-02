"""Reproduce the v0.8.0 selection audit without using those recipes for new work."""

from __future__ import annotations

import argparse
import csv
import io
import math
from itertools import pairwise
from pathlib import Path

from opensolids._conditions._v080 import REVISIONS
from opensolids._profiles import ENTRIES, NoEstimateError, _load
from opensolids._profiles._series import ROOM

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "docs/migration"


def _csv(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def probes(temperatures):
    """Cover both one-sided limits and each open cell of the selection rules."""
    anchors = sorted(temperatures)
    points = set(anchors)
    for t in anchors:
        points.update((math.nextafter(t, -math.inf), math.nextafter(t, math.inf)))
    points.update((a + b) / 2 for a, b in pairwise(anchors))
    return sorted(points)


def _read(profile, key, t):
    try:
        return profile.estimate(key, t)
    except NoEstimateError:
        return None


def audit():
    summary, transitions = [], []
    for entry in ENTRIES:
        old = _load(entry.name)
        series = old._series
        ties = set()
        borrowed = set()
        grouped = set()
        changes = set()
        availability = {}
        for item in series:
            if item.proxy:
                borrowed.add(item.key)
            if item.origin.endswith("_mean"):
                grouped.add(item.key)
        # The old selector was piecewise constant in source between table
        # endpoints, isolated points and the ambient-assumption boundaries.
        anchors = set(ROOM)
        for s in series:
            if s.temperatures:
                anchors.update((s.temperatures[0], s.temperatures[-1]))
                if s.method == "point":
                    anchors.update(s.temperatures)
        ts = probes(anchors)
        for key in old.available_properties():
            previous = None
            for t in ts:
                point = _read(old, key, t)
                if point:
                    source = point.source
                    availability.setdefault(t, set()).add(
                        (source.identifier, source.route, source.condition)
                    )
                    if previous and point.series_number != previous.series_number:
                        changes.add(key)
                        transitions.append(
                            {
                                "profile": old.name,
                                "property": key,
                                "left_K": previous.temperature_K,
                                "right_K": t,
                                "left_series": previous.series_number,
                                "right_series": point.series_number,
                                "left_value": format(previous.value, ".11g"),
                                "right_value": format(point.value, ".11g"),
                                "units": point.units,
                                "left_source": previous.source.identifier,
                                "right_source": source.identifier,
                                "left_condition": previous.source.condition,
                                "right_condition": source.condition,
                                "left_proxy": bool(previous.proxy),
                                "right_proxy": bool(point.proxy),
                            }
                        )
                previous = point
        ties.update(t for t, conditions in availability.items() if len(conditions) > 1)
        summary.append(
            {
                "profile": old.name,
                "series": len(series),
                "v080_revision": REVISIONS[entry.name],
                "changes_without_gap": "|".join(sorted(changes)),
                "proxy_keys": "|".join(sorted(borrowed)),
                "grouped_keys": "|".join(sorted(grouped)),
                "multiple_labels_at_one_T": bool(ties),
                "example_K": min(ties) if ties else "",
            }
        )
    return {
        "profile-audit-0.8.0.csv": _csv(summary),
        "transitions-0.8.0.csv": _csv(transitions),
    }


def condition_map():
    """Export every historical series without choosing a successor for the user."""
    import opensolids as osl

    rows = []
    for name, revision in REVISIONS.items():
        history = osl.migration(name)
        original = _load(name)._series
        if history["revision"] != revision:
            raise ValueError(f"Wrong archived revision for {name}")
        for number, (series, item) in enumerate(
            zip(original, history["inputs"], strict=True), 1
        ):
            if (item["series"], item["key"], item["source"]) != (
                number,
                series.key,
                series.source.identifier,
            ):
                raise ValueError(f"Misidentified {name} series {number}")
            for target in item["condition_ids"]:
                if "|" in target or not any(
                    d.source.identifier == item["source"]
                    and item["current_key"] in d.selection_keys
                    for d in osl.get(target).datasets
                ):
                    raise ValueError(
                        f"Invalid source mapping for {name} series {number}"
                    )
            rows.append(
                {
                    "profile": name,
                    "series": number,
                    "v080_key": item["key"],
                    "source": item["source"],
                    "was_proxy": item["was_proxy"],
                    "was_ambient": item["was_ambient"],
                    "status": item["status"],
                    "current_key": item["current_key"],
                    "condition_ids": "|".join(item["condition_ids"]),
                    "v080_revision": revision,
                }
            )
    return _csv(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    files = audit()
    files["condition-map-0.8.0.csv"] = condition_map()
    for name, text in files.items():
        target = ARCHIVE / name
        if args.write:
            target.write_text(text, encoding="utf8", newline="")
        elif target.read_text(encoding="utf8") != text:
            raise ValueError(f"Stale audit {name}")
        rows = list(csv.DictReader(io.StringIO(text)))
        print(name, len(rows), "rows", len({r["profile"] for r in rows}), "profiles")


if __name__ == "__main__":
    main()
