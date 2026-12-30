"""BAM LCF observations preserve the reported stress criterion, end and break separately."""

from collections import Counter
from hashlib import sha256

import pytest

from opensolids import observations
from opensolids.observations._storage import canonical

# Workbook J8 (RT or nominal °C), J11 (range in %), J250 (criterion),
# J228 (test end). These are cycles, not reversals.
CASES = {
    "001A06f": ("RT", 1.0, 7937, 8130),
    "001A07f": ("600", 0.6, 5283, 5419),
    "001A14f": ("600", 1.6, 551, 2293),
    "002A02f": ("400", 1.6, 1592, 1626),
    "002A15f": ("RT", 1.6, 2592, 3054),
    "003A01f": ("400", 0.6, 15307, 17000),
    "003A18f": ("RT", 1.3, 5036, 5125),
    "004A09f": ("RT", 0.6, 28185, 62535),
    "004A11f": ("600", 0.4, 41106, 44976),
    "004A12f": ("600", 1.0, 1247, 3568),
    "2013P04f": ("600", 1.3, 977, 1254),
    "2013P05f": ("400", 1.0, 4735, 4992),
    "2013P06f": ("400", 1.3, 3080, 3469),
    "2013P10f": ("600", 1.3, 770, 1487),
}


@pytest.fixture(scope="module")
def pilot():
    return observations.pilot()


def test_complete_campaign_and_endpoint(pilot):
    assert (len(pilot), len(pilot.sources), len(pilot.conditions)) == (234, 2, 11)
    assert len(pilot.find(source_id="el-bam-in718")) == 220
    tests = pilot.find(material="SS316L", route="LPBF", method="total_strain_fatigue")
    assert len(tests) == len(CASES) and {r.specimen_id for r in tests} == CASES.keys()
    assert sum(r.value for r in tests) == 118398
    assert sum(r.history["end_cycles"] for r in tests) == 164928
    for r in tests:
        temp, span, nf, end = CASES[r.specimen_id]
        load, h = r.loading, r.history
        assert (
            r.locator == r.specimen_id + "!J250" and r.original["temperature"] == temp
        )
        assert (r.property, r.life_unit, r.unit) == (
            "fatigue_life_cycles",
            "cycle",
            "1",
        )
        assert r.event_observed and not r.right_censored
        assert load["endpoint"] == "maximum_stress_change_10pct"
        assert r.value == r.value_SI == h["criterion_cycles"] == nf
        assert int(load["end_cycles"]) == h["end_cycles"] == end > nf
        assert load["ratio_kind"] == "strain" and load["ratio"] == "-1"
        assert (
            float(load["strain_max_pct"])
            == -float(load["strain_min_pct"])
            == h["strain_amplitude_pct"]
            == span / 2
        )
        assert h["strain_range_pct"] == h["summary_labeled_amplitude_pct"] == span
        assert abs(h["median_range_to_criterion_pct"] - span) < 0.003
        assert r.n == 1 and r.uncertainty is None and r.chemistry["Cr_wt_pct"] == "17.7"
        assert not h["uninterrupted_isothermal_verified"]
        assert r.source_id == r.split_block == "dur-bam"
        assert r.source.attribution["license"] == "CC BY 4.0"
        assert {
            a["filename"] for a in r.support if a["filename"].endswith("MaxMin.lis")
        } == {r.specimen_id + "-LCF-MaxMin.lis"}
        assert len(r.support) == (7 if r.held else 4)
        if not r.held:
            assert (
                h["cycles"]
                == h["strain_review_cycles"]
                == h["stress_same_sign_cycles"]
                == ()
            )
            for key in (
                "post_criterion_strain_review_cycles",
                "post_criterion_stress_same_sign_cycles",
            ):
                assert all(nf < c <= end for c in h[key])


def test_break_locations_and_unbroken_criteria(pilot):
    tests = pilot.find(source_id="dur-bam")
    assert Counter(t.loading["break_location"] for t in tests) == {
        "within gauge length": 8,
        "at extensometer, on top": 2,
        "at extensometer, at the bottom": 1,
        "above the gauge length": 1,
        "not applicable": 2,
    }
    assert {r.specimen_id for r in tests if not r.history["broken"]} == {
        "004A09f",
        "004A11f",
    }
    assert {r.specimen_id for r in tests if "review fracture location" in r.flags} == {
        "001A06f",
        "001A14f",
        "2013P05f",
        "2013P06f",
    }
    assert not pilot.find(source_id="dur-bam", right_censored=True)
    with pytest.raises(observations.AmbiguousObservation):
        pilot.get(source_id="dur-bam", temperature=873.15, held=False)
    with pytest.raises(observations.UnsupportedRequest):
        pilot.evaluate(property="fatigue_life_cycles")


def test_sensor_location_and_temperature_labels(pilot):
    rt = pilot.find(source_id="dur-bam", temperature="RT")
    assert len(rt) == 4 and not pilot.find(source_id="dur-bam", temperature=298.15)
    for r in rt:
        assert r.T_K is r.history["nominal_temperature_degC"] is None
        assert r.history["summary_temperature_degC"] == 25
        assert (
            r.history["radius_target_degC"] is r.history["radius_calibration"] is None
        )
    unbroken = pilot.get(specimen_id="004A09f")
    assert unbroken.history["radius_extrema_to_criterion_degC"] == (11.9, 17.2)
    assert unbroken.history["reported_duration_h"] == 94 and not unbroken.held
    for kelvin, target, count in [(673.15, 351, 4), (873.15, 533, 6)]:
        rows = pilot.find(source_id="dur-bam", temperature=kelvin)
        assert len(rows) == count
        assert all(
            r.history["radius_target_degC"] == target
            and r.history["radius_calibration"]["sacrificial_specimen"]
            for r in rows
        )
    hot = pilot.get(specimen_id="002A02f")
    assert hot.history["post_criterion_stress_same_sign_cycles"] == (1625, 1626)
    assert hot.history["post_criterion_strain_review_cycles"] == (1626,)
    assert hot.history["radius_calibration"]["gauge_top_middle_bottom_degC"] == (
        399,
        402,
        404,
    )


def test_original_interrupted_record_retained(pilot):
    row = pilot.get(held=True)
    assert row.row_id == "f2bd19ae58cf6cff76a31db6" and set(row.holds) == {
        "bam-interruption"
    }
    assert row.specimen_id == "004A11f" and row.event_observed
    data = row.as_dict()
    # Protect the original seven waveform summaries, byte ranges and review.
    assert (
        sha256(canonical(data["history"])).hexdigest()
        == "959d136bd0f82293d13670068dacd11a8f89528bc4d53bb188eb06666ccfe580"
    )
    assert (
        sha256(canonical(data["support"])).hexdigest()
        == "a5385f5632d19192903dcda03f81781f951fe3c748007cef9755f94c2c18f6c2"
    )
