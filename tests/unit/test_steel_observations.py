"""Exact SS316 observations remain separate by heat and never become curves."""

from __future__ import annotations

import json
import math
from collections import Counter
from decimal import Decimal

import pytest

from opensolids import observations as obs
from opensolids.observations import _load
from opensolids.observations._steel import steel
from opensolids.units import UREG


@pytest.fixture(scope="module")
def catalog():
    return steel()


def test_source_identity_and_heats(catalog):
    assert catalog.pack_id == "steel" and len(catalog) == 61
    assert set(catalog.sources) == {"ss-nasa65"}
    source = catalog.sources["ss-nasa65"]
    assert (
        source.sha256
        == "e49fc04ec2e4a894c2f8f5032a1ec8eb19dc9b55669d206e8741ff7a8ac75a27"
    )
    assert "19650024830.pdf" in source.url
    assert "Battelle" in source.attribution["authors"]
    assert "GOV_PUBLIC_USE_PERMITTED" in source.attribution["license"]
    assert "NASA CR-54151" in source.attribution["version"]
    filters = {"material": "SS316", "grade": "AISI Type 316", "route": "wrought"}
    a, b = catalog.discover(**filters)
    assert a.condition_id == "ss-nasa-3a" and b.condition_id == "ss-nasa-4a"
    assert a.condition.form == "1.5 in square × 12 in bar"
    assert b.condition.form == "1.25 in square × 12 in bar"
    assert a.condition.state == b.condition.state == "hot rolled, annealed and pickled"
    assert a.properties == b.properties == ("k", "rho")
    assert a.held_count == b.held_count == 1
    assert len(a.row_ids) == 31 and len(b.row_ids) == 30
    assert set(a.row_ids).isdisjoint(b.row_ids)
    assert set(a.row_ids + b.row_ids) == {r.row_id for r in catalog.find(**filters)}
    for specimen, heat, group in (("3A", "38514", a), ("4A", "18227", b)):
        rows = catalog.find(specimen_id=specimen)
        assert tuple(r.row_id for r in rows) == group.row_ids
        for row in rows:
            assert row.history["specimen_id"] == row.specimen_id == specimen
            assert row.history["heat"] == heat
            assert row.source_id == row.split_block == "ss-nasa65"
            assert row.dependencies == ("ss-nasa65",)
            assert row.research_manifest_sha256 and row.pilot_sha256 is None
            assert row.csv_row and row.track == "stainless"
            assert row.event_observed is row.right_censored is None
            assert row.support[0]["disseminated"] == "DOCUMENT_AND_METADATA"
            assert row.support[0]["category"] == "CONTRACTOR_REPORT"
            assert row.support[0]["distribution"] == "PUBLIC"
            assert (
                row.support[0]["sha256"]
                == "874a44892ba7ae52787e3135664c6ee39bdb8d761b14fbaab91a2133df17e59f"
            )


def test_all_section_means_and_conversions(catalog):
    rows = catalog.find(
        property="k", held=False, method="longitudinal_steady_state_comparison"
    )
    assert len(rows) == 59
    assert Counter((r.specimen_id, r.history["equilibrium"]) for r in rows) == {
        (specimen, eq): 4 if (specimen, eq) == ("4A", 6) else 5
        for specimen in ("3A", "4A")
        for eq in range(1, 7)
    }
    for row in rows:
        f = Decimal(row.original["temperature"])
        assert row.T_K == float(round((f - 32) * 5 / 9 + Decimal("273.15"), 12))
        assert row.unit == "Btu/(hr*ft*delta_degF)" and row.unit_SI == "W/(m*K)"
        assert row.value_SI == pytest.approx(row.value * 1.730734666371391, rel=1e-14)
        assert row.n == 1 and row.review_status == "observation_only"
        assert row.original["temperature_unit"] == "degF"
        assert row.history["reference_material"] == "Armco iron"
        assert row.history["absolute_error_estimate_pct"] == 5
        assert row.history["reproducibility_same_reference_pct"] == 2
        assert row.history["lower_temperature_recheck"] == (
            row.history["equilibrium"] == 6
        )
        assert row.uncertainty is row.uncertainty_SI is None
        assert "IT Btu assumed" in row.flags
        assert (
            catalog.get(
                property="k",
                specimen_id=row.specimen_id,
                temperature=UREG.Quantity(int(f), "degF"),
            ).row_id
            == row.row_id
        )
        assert catalog.get(temperature=row.T_K, row_id=row.row_id).row_id == row.row_id
        assert not catalog.find(
            temperature=math.nextafter(row.T_K, math.inf), row_id=row.row_id
        )


@pytest.mark.parametrize(
    "specimen, f, printed, eq",
    [
        ("3A", 33, "7.50", 2),
        ("3A", 477, "10.12", 6),
        ("3A", 1675, "16.00", 5),
        ("4A", 31, "7.66", 1),
        ("4A", 966, "12.0", 6),
        ("4A", 1734, "16.8", 5),
    ],
)
def test_table_anchors_and_exclusions(catalog, specimen, f, printed, eq):
    row = catalog.get(
        specimen_id=specimen, property="k", temperature=UREG.Quantity(f, "degF")
    )
    table = "B-1" if specimen == "3A" else "B-2"
    assert row.locator == f"Table {table}, {specimen}, equilibrium {eq}, {f} °F"
    assert row.original["value"] == printed
    assert row.history["equilibrium"] == eq


def test_unspecified_density_method_stays_held(catalog):
    rows = catalog.find(held=True)
    assert len(rows) == 2 and {r.specimen_id for r in rows} == {"3A", "4A"}
    assert {r.row_id for r in rows} == {
        r.row_id for r in catalog.find(hold_id="matolich-density-method")
    }
    assert not catalog.find(property="rho", held=False)
    with pytest.raises(obs.AmbiguousObservation):
        catalog.get(property="rho", temperature=293.15)
    for row in rows:
        assert row.property == "rho" and row.review_status == "hold"
        assert row.T_K == 293.15 and row.original["temperature_unit"] == "degC"
        assert row.value == 7.95 and row.value_SI == 7950
        assert row.unit == "g/cm^3" and row.unit_SI == "kg/m^3"
        assert row.method == "density_method_unspecified" and row.n is None
        assert row.history["table"] == "1" and row.history["pdf_page"] == 8
        assert row.uncertainty is None


def test_no_rejected_interpolated_or_substitute_rows(catalog):
    for temp in (0, 70, 73, 82, 750, 800, 879, 1800):
        assert not catalog.find(temperature=UREG.Quantity(temp, "degF"))
    for filters in (
        {"material": "SS316L"},
        {"grade": "AISI Type 316L"},
        {"property": "electrical_resistivity"},
        {"route": "LPBF"},
        {"condition_id": "ss-nasa-4a", "specimen_id": "3A"},
        {"specimen_id": "3a"},
        {"source_id": "ss-bam"},
    ):
        assert not catalog.find(**filters) and not catalog.discover(**filters)
        with pytest.raises(obs.ObservationNotFound):
            catalog.get(**filters)
    with pytest.raises(obs.UnsupportedRequest):
        catalog.evaluate(material="SS316", property="k", temperature=300)
    with pytest.raises(obs.UnsupportedRequest):
        catalog.allowable(material="SS316")


def test_steel_pin_and_detached_metadata(monkeypatch, catalog):
    row = catalog.get("3ad9954c69ede2fe0a91b8f3")
    payload = json.loads(json.dumps(row.as_dict(), allow_nan=False))
    payload["history"]["heat"] = "other"
    assert row.history["heat"] == "38514"
    with pytest.raises(TypeError):
        row.history["heat"] = "other"
    raw = _load._pack_bytes
    monkeypatch.setattr(_load, "_pack_bytes", lambda name: raw(name) + b" ")
    with pytest.raises(obs.IntegrityError, match="Digest mismatch"):
        steel()
