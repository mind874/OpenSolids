"""Review origin tracking, holds and exact filters across all bundled packs."""

import json
from dataclasses import replace

import numpy as np
import pytest

from opensolids import observations as obs
from opensolids.observations import _load
from opensolids.units import UREG


@pytest.fixture(scope="module")
def catalog():
    return obs.bundled()


def test_every_result_retains_its_pack_and_review(catalog):
    seen = set()
    for pack in (
        obs.pilot(),
        obs.experimental(),
        obs.reports(),
        obs.ambench(),
        obs.thermal(),
        obs.steel(),
        obs.service(),
        obs.supplement(),
        obs.creep(),
        obs.expansion(),
        obs.cucrzr(),
        obs.bending(),
        obs.compression(),
        obs.cryogenic(),
        obs.tensile(),
        obs.reversals(),
        obs.thermomechanical(),
        obs.low_temperature(),
        obs.elevated_aluminum(),
        obs.surface_tests(),
        obs.copper_fatigue(),
        obs.nasa_rods(),
        obs.dlr_tension(),
        obs.cold_fatigue(),
        obs.nasa_nickel(),
    ):
        rows = catalog.find(pack_id=pack.pack_id)
        groups = catalog.discover(pack_id=pack.pack_id)
        ids = {r.row_id for r in rows}
        assert ids.isdisjoint(seen)
        assert len(rows) == len(ids) == len(pack)
        assert ids == {uid for c in groups for uid in c.row_ids}
        assert sum(c.held_count for c in groups) == len(pack.find(held=True))
        assert all(
            c.pack_id == pack.pack_id and c.revision == pack.revision for c in groups
        )
        for row in rows:
            # The combined view must not change provenance or erase review notes.
            single = pack.get(row.row_id)
            combined = catalog.get(row.row_id)
            assert single.as_dict() == combined.as_dict()
            assert combined.source is catalog.sources[row.source_id]
            assert combined.condition is catalog.conditions[row.condition_id]
            json.dumps(combined.as_dict(), allow_nan=False)
            assert row.query["pack_id"] == row.pack_id == pack.pack_id
            assert row.revision == pack.revision != catalog.revision
        seen.update(ids)
    assert [r.row_id for r in catalog.find()] == sorted(seen)
    assert len(seen) == len(catalog) == 4566
    assert len(catalog.find(held=True)) == 294


@pytest.mark.parametrize(
    "filters",
    [
        {"material": "SS316", "source_id": "ss-bam"},
        {"material": "SS316L", "pack_id": "steel"},
        {"material": "IN625", "route": "DED", "pack_id": "ambench"},
        {"material": "SS316/316L dual"},
        {"material": "ss316l"},
        {"material": "C101"},
        {"material": "C110", "grade": "C10100"},
        {"material": "Al6061", "state": "T6"},
        {"material": "Al6061-T6", "state": "T6511"},
        {"material": "Al6061-T6511", "property": "sigma_y"},
        {"pack_id": "reports", "source_id": "ss-bam"},
        {"pack_id": "experimental", "hold_id": "aerojet-head-travel"},
        {"pack_id": "bundled"},
        {"specimen_id": "004A11f", "review_status": "observation_only"},
        {"hold_id": "author-grade-link", "held": False},
        {"held": True, "right_censored": True},
    ],
)
def test_no_family_or_pack_fallback(catalog, filters):
    assert not catalog.discover(**filters)
    assert not catalog.find(**filters)
    with pytest.raises(obs.ObservationNotFound):
        catalog.get(**filters)


def test_history_and_event_filters_are_independent_of_holds(catalog):
    # A known stress criterion and an unknown uninterrupted life can coexist.
    row = catalog.get(
        event_observed=True,
        right_censored=False,
        life_unit="cycle",
        specimen_id="004A11f",
    )
    assert row.specimen_id == "004A11f" and row.held
    assert row.history["uninterrupted_isothermal_verified"] is False
    assert row.history["broken"] is False
    assert row.history["criterion_cycles"] < row.history["end_cycles"]
    assert (
        catalog.get(row.row_id, held=True, hold_id="bam-interruption").row_id
        == row.row_id
    )
    assert not catalog.find(row_id=row.row_id, held=False)
    runouts = catalog.find(event_observed=False)
    assert len(runouts) == 37
    assert {r.pack_id for r in runouts} == {
        "bending",
        "reversals",
        "copper-fatigue",
        "cold-fatigue",
    }
    assert len(catalog.find(right_censored=True, life_unit="cycle")) == 18
    assert len(catalog.find(right_censored=True, life_unit="reversal")) == 19
    assert [r.row_id for r in runouts] == [
        r.row_id for r in catalog.find(right_censored=True)
    ]
    # Unknown or inapplicable event status matches neither boolean, even on a hold.
    assert len(catalog.find(held=False, right_censored=False)) == 401
    assert len(catalog.find(held=False, event_observed=True)) == 401
    assert not catalog.find(event_observed=True, pack_id="thermal")
    assert len(catalog.find(held=False, event_observed=True, life_unit="cycle")) == 196
    assert len(catalog.find(held=True, hold_id="author-grade-link")) == 3
    assert sum(len(r.holds) == 2 for r in catalog.find(pack_id="reports")) == 2


@pytest.mark.parametrize(
    "unit,magnitude,source",
    [
        ("degC", 800, "el-bam-in718"),
        ("degF", 1472, "el-bam-in718"),
        ("degF", -423, "cv-aerojet"),
        ("degF", 400, "cv-aerojet"),
    ],
)
def test_offset_scales_cannot_round_to_an_adjacent_request(
    catalog, unit, magnitude, source
):
    rows = catalog.find(source_id=source, temperature=UREG.Quantity(magnitude, unit))
    assert rows
    for limit in (-np.inf, np.inf):
        q = UREG.Quantity(np.nextafter(float(magnitude), limit), unit)
        assert not catalog.find(source_id=source, temperature=q)


def test_duplicate_ids_do_not_merge(monkeypatch):
    pack = obs.pilot()
    monkeypatch.setattr(obs, "experimental", lambda: replace(pack, pack_id="other"))
    with pytest.raises(obs.IntegrityError, match="Duplicate"):
        obs.bundled()


@pytest.mark.parametrize(
    "file",
    [
        "pilot.json",
        "experimental.json",
        "_reports/reports.json",
        "_ambench/ambench.json",
        "_steel/steel.json",
        "_thermal/thermal.json",
        "_service/service.json",
        "_supplement/supplement.json",
        "_creep/creep.json",
        "_expansion/expansion.json",
        "_cucrzr/cucrzr.json",
        "_bending/bending.json",
        "_compression/compression.json",
        "_cryogenic/cryogenic.json",
        "_tensile/tensile.json",
        "_reversals/reversals.json",
        "_thermomechanical/thermomechanical.json",
        "_low_temperature/low_temperature.json",
    ],
)
def test_no_partial_bundled_catalog_on_changed_bytes(monkeypatch, file):
    original = _load._pack_bytes

    def altered(filename):
        return original(filename) + (b" " if filename == file else b"")

    monkeypatch.setattr(_load, "_pack_bytes", altered)
    with pytest.raises(obs.IntegrityError, match="Digest mismatch"):
        obs.bundled()
