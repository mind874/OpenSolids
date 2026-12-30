"""Compare all frozen audit requests with the active OpenSolids installation.

Run with a source checkout on PYTHONPATH or an installed wheel. The original
commit must be present locally. This tool never fetches or switches branches.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import subprocess
import sys
from collections import Counter, defaultdict

from verify_baseline import BASE, INVENTORY, ROOT, baseline

import opensolids as osl
from opensolids.units import CANONICAL_UNITS

AUDIT = ROOT / "tests/fixtures/verification/replay.csv"
AUDIT_SHA256 = "16f5169b25f36fd08873b11f4d59b05c3a3d8ca7b6ea0b8957972ae196ebfbaf"
OUTPUT = ROOT / "docs/migration"
PROBE = ROOT / "tools/_legacy_probe.py"


def requests():
    if hashlib.sha256(AUDIT.read_bytes()).hexdigest() != AUDIT_SHA256:
        raise ValueError("Replay fixture changed")
    if (ROOT / "research").exists():
        manifest = (ROOT / "research/manifest.sha256").read_bytes()
        if (
            hashlib.sha256(manifest).hexdigest() != INVENTORY
            or (AUDIT_SHA256 + "  checks/replay.csv")
            not in manifest.decode().splitlines()
        ):
            raise ValueError("Unexpected research inventory")
    with AUDIT.open(encoding="utf-8") as f:
        rows = [
            {**r, "units": CANONICAL_UNITS[r["property"]]} for r in csv.DictReader(f)
        ]
    if len(rows) != 330 or sum(int(r["observations"]) for r in rows[:298]) != 974:
        raise ValueError("Unexpected replay population")
    return rows


def capture_prior(rows):
    with baseline() as (root, env):
        data = subprocess.run(
            [sys.executable, "-I", "-B", str(PROBE), str(root)],
            text=True,
            input=json.dumps(rows),
            check=True,
            stdout=subprocess.PIPE,
            cwd=ROOT,
            env=env,
        )
        return json.loads(data.stdout)


def coverage():
    point_index = {}
    for hit in osl.search():
        mat = osl.material(hit.id)
        for key in hit.property_coverage:
            for row in mat.curve(key).metadata.get("evidence", ()):
                result = mat.evaluate(key, row["T_K"], purpose="reference")
                if (
                    result.row_ids != (row["row_id"],)
                    or result.value != row["value_SI"]
                ):
                    raise ValueError("Discrete identity mismatch")
                if row["row_id"] in point_index:
                    raise ValueError("Multiple point owners")
                point_index[row["row_id"]] = hit.id
    raw = {}
    for obs in osl.observations.bundled().find():
        if obs.row_id in raw or obs.row_id in point_index:
            raise ValueError("Multiple observation owners")
        raw[obs.row_id] = obs
    return point_index, raw


def compare(query, old, point_index, raw):
    if (old["id"], old["default"], old["strict"]) != (
        query["selected"],
        query["default"],
        query["strict"],
    ):
        raise ValueError(f"Unexpected historical behavior {query['query']}")
    t = float(query["T_K"])
    prop = query["property"]
    ids = query["row_ids"].split("|")
    refs = sorted({point_index[x] for x in ids if x in point_index})
    point_hits = sum(x in point_index for x in ids)
    obs_hits = sum(x in raw for x in ids)
    held_hits = sum(x in raw and raw[x].held for x in ids)
    result = {
        "experiment": query["experiment"],
        "target": query["target"],
        "query": query["query"],
        "property": prop,
        "T_K": query["T_K"],
        "units": query["units"],
        "old_id": old["id"],
        "old_status": query["status"],
        "old_default": old["default"],
        "old_strict": old["strict"],
        "old_clipped_operands": query["out_of_range_inputs"],
        "old_input_review": query["input_review"],
        "old_sources": old["sources"],
        "old_revision": BASE,
        "new_version": osl.__version__,
        "resolved_identity": "",
        "new_id": "",
        "new_status": "",
        "new_sources": "",
        "new_revision": "",
        "new_value_SI": "",
        "delta_SI": "",
        "new_clipped": False,
        "reference_change": "not applicable",
        "decision": "",
        "study_rows": len(ids),
        "point_rows": point_hits,
        "point_conditions": "|".join(refs),
        "observation_rows": obs_hits,
        "held_observation_rows": held_hits,
    }
    try:
        mat = osl.material(query["query"])
    except osl.MaterialUnavailableError as error:
        if not error.canonical_id:
            raise ValueError("Unidentified material") from error
        result.update(
            resolved_identity=error.canonical_id,
            new_status="requires condition",
            decision="require explicit identity and study condition",
        )
        return result

    result.update(
        resolved_identity=mat.id, new_id=mat.id, new_revision=mat.data_revision
    )
    if mat.id != old["id"]:
        raise ValueError(f"Unreviewed identity change {query['query']}")
    if prop not in mat.available_properties():
        try:
            mat.evaluate(prop, t, units=query["units"], purpose="reference")
        except KeyError:
            result.update(
                new_status="missing property",
                decision=(
                    "withdraw unsupported handbook strength"
                    if mat.id == "al-6061-t6"
                    else "withdraw mixed product and grade"
                    if prop.startswith("sigma")
                    else "retain missing property"
                ),
            )
            return result
        raise ValueError("Unadvertised result")
    curve = mat.curve(prop)
    source_id = curve.source_ref.source_id
    result["new_sources"] = source_id
    if (mat.id, prop, source_id) != ("ss316", "k", "nist-cryo-src:stainless-steel-316"):
        raise ValueError(f"Unreviewed active selection {mat.id}.{prop}")
    if not curve.valid_T_min <= t <= curve.valid_T_max:
        try:
            mat.evaluate(prop, t, purpose="reference")
        except ValueError:
            result.update(
                new_status="outside interval",
                decision="restrict SS316 to NIST data and equation",
            )
            return result
        raise ValueError("Unexpected out-of-domain value")
    response = mat.evaluate(prop, t, units=query["units"], purpose="reference")
    direct = getattr(mat, prop)(t, units=query["units"], policy="raise")
    if (
        response.clamped
        or response.extrapolated
        or response.value != direct
        or response.units != query["units"]
        or response.temperature_K != response.evaluated_temperature_K
        or not math.isfinite(response.value)
        or response.reference_temperature_K is not None
    ):
        raise ValueError("Unreviewed numerical behavior")
    result.update(
        new_status="reference fit",
        new_value_SI=format(response.value, ".10g"),
        delta_SI=format(response.value - old["value"], ".8g"),
        decision="replace stitched table with NIST equation",
    )
    return result


def render(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["experiment"], row["target"]].append(row)
        groups[row["experiment"], "ALL"].append(row)
    for (experiment, name), group in sorted(groups.items()):
        counts = Counter(r["new_status"] for r in group)
        yield {
            "experiment": experiment,
            "target": name,
            "requests": len(group),
            "old_finite": sum(r["old_default"] == "finite" for r in group),
            "old_clips": sum(bool(r["old_clipped_operands"]) for r in group),
            "new_finite": counts["reference fit"],
            "requires_condition": counts["requires condition"],
            "property_unavailable": counts["missing property"],
            "outside_interval": counts["outside interval"],
            "new_clips": sum(bool(r["new_clipped"]) for r in group),
            "requests_with_point_rows": sum(r["point_rows"] > 0 for r in group),
            "requests_with_observations": sum(r["observation_rows"] > 0 for r in group),
            **{
                key: sum(r[key] for r in group)
                for key in (
                    "study_rows",
                    "point_rows",
                    "observation_rows",
                    "held_observation_rows",
                )
            },
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    queries = requests()
    old = capture_prior(queries)
    points, raw = coverage()
    rows = [
        compare(q, prior, points, raw) for q, prior in zip(queries, old, strict=True)
    ]
    summary = list(summarize(rows))
    for filename, contents in (
        ("replay.csv", render(rows)),
        ("summary.csv", render(summary)),
    ):
        path = OUTPUT / filename
        if args.write:
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(contents.encode())
        elif path.read_bytes() != contents.encode():
            raise ValueError(f"Review changed replay results in {filename}")
    for total in summary:
        if total["target"] == "ALL":
            print(total)


if __name__ == "__main__":
    main()
