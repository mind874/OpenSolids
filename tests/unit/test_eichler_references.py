"""Four 316L series means or comparators without a fabricated continuum."""

import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

import opensolids as osl
from opensolids.units import UREG

ROOT = Path(__file__).resolve().parents[2]
SERIES = {
    0: ("ss316l-rolled-eichler", "wrought", "unknown", 16.0),
    1: ("ss316l-lpbf-horizontal-eichler", "LPBF", "horizontal", 15.34),
    2: ("ss316l-lpbf-upright-eichler", "LPBF", "upright", 15.32),
    4: ("ss316l-lpbf-fresh-eichler", "LPBF", "unknown", 15.12),
}


@pytest.mark.parametrize("number", SERIES)
def test_published_value_and_temperature_scope(number):
    cid, route, orientation, k = SERIES[number]
    mat = osl.material(f"Eichler 316L series {number}")
    assert mat.id == cid
    assert mat.metadata["orientation"] == orientation
    assert mat.metadata["family"] == "SS316L"
    assert mat.metadata["route"] == route
    assert set(mat.available_properties()) == {"k"}
    curve = mat.curve("k")
    assert curve.temperatures == (323.15,)
    for scale, value in (("K", 323.15), ("degC", 50), ("degF", 122)):
        p = osl.evaluate(cid, "k", UREG.Quantity(value, scale), purpose="reference")
        assert p.value == k and p.uncertainty is None
        assert p.temperature_K == 323.15
        (row,) = p.evidence
        assert row["n"] is None and row["protocol_discs"] == 3
        assert row["basis"] == "measured"
        assert f"series {number}" in row["locator"]
        assert p.sources[0].metadata["doi"] == "10.3390/jmmp8040166"
        assert p.sources[0].metadata["sha256_basis"] == "Original publisher PDF"
        for side in (-math.inf, math.inf):
            t = UREG.Quantity(math.nextafter(value, side), scale)
            assert not curve.supports(t)
            with pytest.raises(ValueError):
                osl.evaluate(cid, "k", t, purpose="reference")
    assert not curve.supports([298.15, 323.15])
    with pytest.raises(ValueError):
        osl.evaluate(cid, "k", 323.16, purpose="reference")


def test_no_cross_grade_route_or_disputed_powder_substitution():
    data = json.loads(
        (ROOT / "tools/data/eichler2024.json").read_text(encoding="utf-8")
    )
    held = {r["series"] for r in data["series"] if r.get("hold") == "powder-conflict"}
    assert held == {3, 5}

    def matches(target, t=323.15):
        return {
            r.id for r in osl.search(target, required_properties="k", temperature=t)
        }

    assert matches("316L") == {s[0] for s in SERIES.values()}
    assert matches("316L AM") == {s[0] for s in SERIES.values() if s[1] == "LPBF"}
    assert matches("316L AM", 298.15) == {"ss316l-ded-bhandari"}
    assert not matches("316") and not matches("316/316L")
    for n in held:
        assert not matches(f"Eichler 316L series {n}")


def test_controlled_transcription_rebuild():
    spec = importlib.util.spec_from_file_location("eichler", ROOT / "tools/eichler.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    src, records = builder.records()
    assert len(records) == 4
    for r in records:
        material = osl.material(r["id"])
        assert material.metadata["details"] == r["metadata"]["details"]
        result = material.evaluate("k", 323.15, purpose="reference")
        assert result.sources[0].metadata["sha256"] == src["metadata"]["sha256"]
        evidence = r["properties"]["k"]["metadata"]["evidence"][0]
        assert json.loads(json.dumps(dict(result.evidence[0]))) == evidence


def test_pdf_figures_and_reported_results():
    path = ROOT / ".research-work/eichler/eichler.pdf"
    if not path.is_file():
        pytest.skip("Optional unchanged publisher PDF")
    # Isolate the reader's native extension from the long-running test process.
    if importlib.util.find_spec("pymupdf") is None:
        pytest.skip("Optional PDF reader required by the builder")
    subprocess.run(
        [sys.executable, "-B", "tools/eichler.py", "--raw", str(path.parents[1])],
        cwd=ROOT,
        check=True,
    )
