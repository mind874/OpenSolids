"""Exercise the installed surface on every point, alias and provider condition."""

import json
import math
import socket

import numpy as np
import pytest

import opensolids as osl
from opensolids.units import UREG


def test_every_discrete_point_round_trips_through_units_and_original_row():
    seen = set()
    cases = []
    for hit in osl.search():
        material = osl.material(hit.id)
        info = osl.describe(material.id)
        assert info["id"] == hit.id and info["data_revision"] == hit.data_revision
        assert set(info["properties"]) == set(material.available_properties())
        for key, desc in info["properties"].items():
            if desc["model"] != "discrete":
                continue
            curve = material.curve(key)
            assert tuple(desc["temperatures_K"]) == curve.temperatures
            assert not curve.supports(math.nextafter(curve.valid_T_min, -1))
            assert not curve.supports(math.nextafter(curve.valid_T_max, math.inf))
            assert curve.supports(curve.temperatures)
            for evidence in curve.metadata["evidence"]:
                row_id = evidence["row_id"]
                assert row_id not in seen
                seen.add(row_id)
                t = UREG.Quantity(
                    float(evidence["temperature"]), evidence["temperature_unit"]
                )
                result = material.evaluate(
                    key, t, purpose="reference", units=evidence["unit"]
                )
                point = osl.point(row_id, purpose="reference", units=evidence["unit"])
                assert point.query == row_id and point.material_id == material.id
                assert (
                    point.property_key == key
                    and result.row_ids == point.row_ids == (row_id,)
                )
                assert point.value == result.value
                assert point.value == pytest.approx(float(evidence["value"]), rel=2e-12)
                assert result.temperature_K == evidence["T_K"]
                assert not (point.extrapolated or point.clamped)
                assert point.evidence[0]["locator"]
                if evidence["uncertainty"]:
                    assert point.uncertainty[0]["value"] == pytest.approx(
                        float(evidence["uncertainty"])
                    )
                    assert point.uncertainty[0]["kind"] == evidence["uncertainty_kind"]
                else:
                    assert point.uncertainty is None
                cases.append((hit.id, key, result.temperature_K))
    assert len(cases) == len(seen) == 460
    assert len(set(cases)) == len(cases)
    with pytest.raises(KeyError):
        osl.point(
            "bab966693dc6049f26be27b1", purpose="reference"
        )  # dynamic observation only


def test_fit_and_point_arrays_permute_without_hidden_state():
    for hit in osl.search():
        mat = osl.material(hit.id)
        for key in hit.property_coverage:
            curve = mat.curve(key)
            values = curve.temperatures
            t = (
                np.asarray(values)
                if values is not None
                else np.linspace(curve.valid_T_min, curve.valid_T_max, 11)
            )
            stack = np.column_stack((t[::-1], t))[:, ::-1]
            response = mat.evaluate(key, stack, purpose="reference")
            expected = np.array([curve(v) for v in t])
            np.testing.assert_allclose(
                response.value,
                np.column_stack((expected, expected[::-1])),
                rtol=5e-11,
                atol=5e-15,
            )
            assert response.value.shape == stack.shape and not response.clamped.any()
            assert curve(np.zeros((2, 0))).shape == (2, 0)
            assert not response.value.flags.writeable
            json.dumps(response.as_dict(), allow_nan=False)
            for endpoint, toward in [(t[0], 0.0), (t[-1], np.inf)]:
                with pytest.raises(ValueError):
                    curve([t[0], np.nextafter(endpoint, toward)])
            with pytest.raises(ValueError):
                curve([t[0], float("inf")])
            for bad in (True, -1, "77", 77 * UREG.second):
                with pytest.raises((ValueError, TypeError)):
                    curve(bad)


def test_unified_observation_catalog_preserves_origin_and_prohibits_evaluation():
    db = osl.observations.bundled()
    assert len(db) == 4566 and len(db.find(held=True)) == 294
    assert len({o.row_id for o in db.find()}) == len(db)
    assert {o.pack_id for o in db.discover()} == {
        "bam-pilot",
        "experimental",
        "reports",
        "ambench",
        "steel",
        "thermal",
        "service",
        "supplement",
        "creep",
        "expansion",
        "cucrzr",
        "bending",
        "compression",
        "cryogenic",
        "tensile",
        "reversals",
        "thermomechanical",
        "low-temperature",
        "elevated-aluminum",
        "surface-tests",
        "copper-fatigue",
        "nasa-rods",
        "dlr-tension",
        "cold-fatigue",
        "nasa-nickel",
    }
    assert len(db.find(material="C110")) == 14
    assert not db.find(material="C101")
    assert db.get("bab966693dc6049f26be27b1").pack_id == "bam-pilot"
    assert db.discover(material="Al6061-T6511")
    with pytest.raises(osl.observations.UnsupportedRequest):
        db.allowable()
    with pytest.raises(osl.observations.UnsupportedRequest):
        db.evaluate(material="IN718", temperature=1073.15, property="E")


def test_every_public_lookup_works_offline(monkeypatch):
    def no_network(*args, **kwargs):
        raise RuntimeError("Network activity forbidden in lookup tests")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket, "getaddrinfo", no_network)
    receipt = osl.verify_installation()
    assert receipt["materials"] == 81 and receipt["code_version"] == "0.9.0"
    assert sum(v["records"] for v in receipt["observations"].values()) == 4566
    assert sum(v["discrete_points"] for v in receipt["providers"].values()) == 460
    assert sum(v["properties"] for v in receipt["providers"].values()) == 130
    assert osl.evaluate("ss316", "k", 77, purpose="reference").value > 0
    assert osl.search("IN625", route="LPBF")
    assert osl.observations.pilot().get("bab966693dc6049f26be27b1").value_SI == 142e9
