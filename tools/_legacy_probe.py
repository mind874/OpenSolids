"""Standalone child process used by replay.py exclusively on the archived 0.3 tree."""

import json
import math
import sys
from pathlib import Path

# Import the old package in its own isolated process to avoid global registry leaks.
root = Path(sys.argv[1])
sys.path[:0] = [
    str(root / "src"),
    *(str(p) for p in sorted((root / "packages").glob("*/src"))),
]
import opensolids as legacy

if not Path(legacy.__file__).resolve().is_relative_to(root):
    raise RuntimeError("Legacy lookup imported the wrong package")


def call(mat, row, policy):
    try:
        y = getattr(mat, row["property"])(
            float(row["T_K"]), units=row["units"], policy=policy
        )
    except (KeyError, ValueError, AssertionError) as exc:
        return type(exc).__name__, None
    if not math.isfinite(y):
        raise ValueError("Nonfinite archived output")
    return "finite", float(y)


def capture(row):
    try:
        mat = legacy.material(row["query"])
    except KeyError:
        return {
            "id": "",
            "default": "KeyError",
            "strict": "KeyError",
            "value": None,
            "sources": "",
        }
    default, value = call(mat, row, None)
    strict, _ = call(mat, row, "raise")
    sources = []
    if value is not None:
        key = row["property"]
        for field in ("k", "cp", "rho") if key == "diffusivity" else (key,):
            if field == "rho" and "rho" not in mat.available_properties():
                sources.append(f"density_ref={mat.density_ref}")
            else:
                sources.append(mat.curve(field).source_ref.source_id)
    return {
        "id": mat.id,
        "default": default,
        "strict": strict,
        "value": value,
        "sources": "|".join(sources),
    }


if __name__ == "__main__":
    print(json.dumps([capture(r) for r in json.load(sys.stdin)], allow_nan=False))
