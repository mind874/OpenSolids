"""NIST mds2-3044 v1.0.3. Check the logbook, censoring and review boundaries offline."""

import json
from collections import Counter
from hashlib import sha256

import pytest

from opensolids.observations import IntegrityError, UnsupportedRequest, _load
from opensolids.observations._bending import bending


@pytest.fixture(scope="module")
def db():
    return bending()


def test_all_counted_workbook_rows(db):
    rows = db.find(
        material="IN718",
        route="LPBF",
        method="rotating_beam_fatigue",
        property="fatigue_life_cycles",
        temperature="unknown",
        life_unit="cycle",
    )
    assert db.pack_id == "bending" and len(rows) == len(db) == 54
    assert len(db.discover()) == 4 and len({r.specimen_id for r in rows}) == 54
    assert not db.find(temperature="RT") and not db.find(temperature=303.15)
    assert Counter((r.condition_id, r.event_observed) for r in rows) == {
        ("nl-718-zero", True): 13,
        ("nl-718-zero", False): 1,
        ("nl-718-one", True): 12,
        ("nl-718-one", False): 4,
        ("nl-718-two", True): 8,
        ("nl-718-two", False): 6,
        ("nl-718-polished", True): 5,
        ("nl-718-polished", False): 5,
    }
    # Independently hashed from the CSV export, row number plus B,G,I,N for
    # every populated I cell in source order. Keep the missing N5 empty.
    records = []
    for r in sorted(rows, key=lambda r: r.history["workbook_row"]):
        h, load = r.history, r.loading
        index = h["workbook_row"]
        assert r.locator == f"30um Layer Height!I{index} | specimen {r.specimen_id}"
        assert (
            r.condition.orientation.startswith("Vertical")
            and "HIP" in r.condition.state
        )
        assert r.unit == r.unit_SI == "1" and r.value == r.value_SI
        assert r.n == 1 and r.uncertainty is r.uncertainty_SI is r.T_K is None
        assert h["specimen_temperature_approx_degC"] == (28, 32)
        assert not h["uninterrupted_isothermal_verified"]
        assert load["control"] == "force" and load["endpoint"] == "load_drop_50pct"
        assert load["ratio"] == "-1" and load["ratio_kind"] == "stress"
        assert int(load["frequency_Hz"]) == h["rotation_rpm"] / 60 == 100
        assert h["nominal_stress_amplitude_Pa"] == int(load["max_stress_MPa"]) * 1e6
        assert h["fillet_radius_mm"] == (20 if r.specimen_id.endswith(".4") else 10.15)
        assert h["end_cycles"] == int(load["end_cycles"])
        assert h["criterion_cycles"] == (None if r.right_censored else r.value)
        assert r.value == min(10_000_000, h["end_cycles"])
        assert (
            r.right_censored == ("right censored" in r.flags) == (r.basis == "derived")
        )
        spread = h["stress_variability_MPa"]
        records.append(
            f"{index},{r.specimen_id},{load['max_stress_MPa']},{load['end_cycles']},{'' if spread is None else spread}\n"
        )
    assert (
        sha256("".join(records).encode()).hexdigest()
        == "28dd01437ea0460373a19804dd47bf0924b63ca13e44897ac7e6eedfcca2daeb"
    )
    # Unfilled count cells without the usual red highlight.
    assert not db.find(specimen_id="9.1") and not db.find(specimen_id="23.2")


def test_runouts_keep_end_counts_and_document_status_basis(db):
    for kind, expected in (
        ("explicit", "1.2 2.4 5.1 6.1 6.2 8.1 9.4 10.1 10.2 17.1 21.1 24.3"),
        ("inferred", "3.4 4.4 10.4 20.2"),
    ):
        runs = db.find(right_censored=True, flag=kind + " runout")
        assert {r.specimen_id for r in runs} == set(expected.split())
        assert all(r.history["status_basis"] == kind + "_runout" for r in runs)
        assert all(r.value == 10_000_000 < r.history["end_cycles"] for r in runs)
    events = db.find(event_observed=True)
    assert len(events) == 38
    assert all(r.history["status_basis"] == "load_drop_by_protocol" for r in events)
    restarted = db.get(specimen_id="6.2")
    assert restarted.history["end_cycles"] == 304_730_636
    assert restarted.history["restarts"] and "multiple restarts" in restarted.flags
    assert db.get(specimen_id="1.1").value == 3_971_350
    assert db.get(flag="possible force bias").specimen_id == "1.1"
    assert db.get(flag="possible anomaly").history["stress_variability_MPa"] is None
    assert {r.specimen_id for r in events if r.history["separated"] is not None} == {
        "5.3"
    }
    intact = db.get(specimen_id="5.3")
    assert intact.history["separated"] is False and intact.loading["broken"] == "No"


def test_count_dispute_and_no_model(db):
    held = db.get(held=True)
    assert len(db.find(held=False)) == 53 and held.row_id == "1bad6cb52a00e24f45bec856"
    assert held.specimen_id == "6.4" and held.review_status == "hold"
    assert set(held.holds) == {"ni-cycles"} and held.event_observed
    assert held.value == held.history["end_cycles"] == 396_119
    assert held.history["plot_cycles"] == 396_199
    assert "700 MPa, 396199 cycles" in held.loading["status_locator"]
    assert held.history["gauge_diameter_mm"] == 4.058
    with pytest.raises(TypeError):
        held.history["end_cycles"] = 396199
    for call in (db.evaluate, db.allowable):
        with pytest.raises(UnsupportedRequest):
            call(material="IN718")


def test_measurement_authority_and_dependencies(db):
    row = db.get(specimen_id="6.2")
    assert row.source_id == row.split_block == "nl-kafka-log"
    assert (
        row.dependencies
        == tuple(sorted(db.sources))
        == ("nl-kafka-log", "nl-kafka-paper", "nl-kafka-plot")
    )
    assert len(db.source_links) == 2
    assert (
        row.source.doi == "10.18434/mds2-3044"
        and "v1.0.3" in row.source.attribution["version"]
    )
    assert row.source.rights_url == "https://www.nist.gov/open/license"
    assert (
        row.source.sha256
        == "5b03cd4ab7c12ebbdb17cf4b9ca68cc50bd23b5990c1280612d02f992922f174"
    )
    assert all("citation only" in db.sources[s].rights for s in row.dependencies[1:])
    assert len(row.support) == 7 and all(
        len(item["sha256"]) == 64 for item in row.support
    )
    assert {s.url for s in db.sources.values()} <= {item["url"] for item in row.support}
    assert row.revision == db.revision and row.research_manifest_sha256
    assert json.loads(json.dumps(row.as_dict(), allow_nan=False))["right_censored"]


def test_modified_pack_fails_closed(monkeypatch):
    original = _load._pack_bytes("_bending/bending.json")
    monkeypatch.setattr(_load, "_pack_bytes", lambda _: original + b" ")
    with pytest.raises(IntegrityError, match="Digest mismatch"):
        bending()
