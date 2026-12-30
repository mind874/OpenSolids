"""Paired AlSi10Mg and RAM2 measurements and fits from Adams and Shenton, 2024."""

from collections import Counter

import pytest

from opensolids.observations import (
    AmbiguousObservation,
    IntegrityError,
    UnsupportedRequest,
    _load,
)
from opensolids.observations._cryogenic import cryogenic


@pytest.fixture(scope="module")
def db():
    return cryogenic()


def test_selection_and_credits(db):
    assert db.pack_id == "cryogenic"
    assert len(db) == 64 and len(db.discover()) == 8
    for family in ("AlSi10Mg", "Al6061-modified"):
        assert len(db.find(material=family, route="unknown")) == 32
        assert len(db.find(material=family, held=False)) == 22
    for route in ("LPBF", "AM", "wrought"):
        assert not db.find(route=route)
    for family in ("Al6061", "Al6061-T6", "Al6061-T6511", "A6061-RAM2"):
        assert not db.find(material=family)
    assert len(db.find(material="Al6061-modified", grade="A6061-RAM2")) == 20
    assert len(db.find(material="Al6061-modified", grade="Al6061-RAM2")) == 12
    assert not db.find(temperature="RT") and not db.find(temperature=293)
    assert {sid: s.doi for sid, s in db.sources.items()} == {
        "aa-adams": "10.1088/1757-899X/1302/1/012006",
        "aa-shenton": "10.1088/1757-899X/1301/1/012171",
    }
    assert Counter(r.source_id for r in db.find()) == {"aa-adams": 40, "aa-shenton": 24}
    for r in db.find():
        assert r.split_block == r.source_id and r.dependencies == (r.source_id,)
        assert r.condition.state == "printed, post-build treatment unknown"
        assert {"state partly unknown", "route unknown"} <= set(r.flags)
        assert ("identity scope" in r.flags) == (
            r.condition.material == "Al6061-modified"
        )
        assert r.track == "am6061" and r.original["temperature_unit"] == "K"
        assert r.uncertainty is r.uncertainty_SI is None
        assert r.revision == db.revision and r.research_manifest_sha256
        assert r.source.rights == r.source.attribution["license"] == "CC BY 4.0"
        assert r.source.rights_url == "https://creativecommons.org/licenses/by/4.0/"
        assert r.condition.grade in r.source.attribution["changes"]
        assert r.source.sha256 == r.support[0]["sha256"]
        assert r.source.url == r.support[0]["url"]


@pytest.mark.parametrize(
    "grade,prefix,expected",
    [
        (
            "AlSi10Mg",
            "Adams",
            {
                "XY": [(459, 73.4), (531, 70.6), (499, 90.3), (414, 61.3), (511, 72.0)],
                "ZX": [(449, 59.4), (457, 65.0), (465, 62.9), (511, 60.7), (678, 77.8)],
            },
        ),
        (
            "A6061-RAM2",
            "Adams-RAM2",
            {
                "XY": [(532, 76.1), (627, 76.1), (564, 73.8), (552, 76.9), (564, 77.7)],
                "ZX": [(604, 78.7), (615, 71.9), (398, 87.5), (482, 78.0), (483, 73.0)],
            },
        ),
    ],
)
def test_adams_ten_paired_specimens_per_material(db, grade, prefix, expected):
    # Table 4. Each tuple is a single specimen column, MPa then GPa.
    assert len(db.find(temperature=20, grade=grade, method="uniaxial_tensile")) == 20
    for direction, columns in expected.items():
        for i, (uts, modulus) in enumerate(columns, 1):
            sid = f"{prefix}-{direction}-{i}"
            with pytest.raises(AmbiguousObservation):
                db.get(specimen_id=sid)
            a = db.get(specimen_id=sid, property="sigma_uts")
            b = db.get(specimen_id=sid, property="E")
            assert (
                a.locator
                == b.locator
                == f"Table 4, p. 5, {grade}, {direction}, sample {i}"
            )
            assert a.condition.grade == b.condition.grade == grade
            assert ("rounding_note" in b.history) == (
                grade == "AlSi10Mg" and direction == "ZX"
            )
            assert (a.value, a.unit, a.value_SI) == (uts, "MPa", uts * 1e6)
            assert (b.value, b.unit, b.value_SI) == (modulus, "GPa", modulus * 1e9)
            for row in (a, b):
                assert row.unit_SI == "Pa" and row.n == 1 and not row.held
                assert (
                    row.history["sample_column"] == i
                    and "OpenSolids" in row.history["specimen_id_basis"]
                )
                assert row.history["speed_mm_per_s"] == 0.016
                assert row.history["medium"] == "liquid hydrogen"
                assert row.history["print_direction"] == direction
    assert not db.find(property="elongation") and not db.find(property="sigma_y")


def test_signed_strain_references(db):
    cases = db.find(property="eps_th", temperature=77, reference_temperature=293)
    assert {r.condition_id: r.value for r in cases} == {
        "aa-shenton-si-xy": -0.00407,
        "aa-shenton-si-z": -0.00424,
        "aa-shenton-ram-xy": -0.00475,
        "aa-shenton-ram-z": -0.00462,
    }
    for r in cases:
        assert not r.held and r.unit == r.unit_SI == "1" and r.value_SI == r.value
        assert r.expansion_kind == "axial strain" and r.basis == "measured"
        assert r.specimen_id is None and r.n is None and r.reference_K == 293.0
        if r.condition.grade == "Al6061-RAM2":
            assert (
                r.history["table_label"] == "Al6061RAM2-" + r.history["print_direction"]
            )
    assert not db.find(reference_temperature=293.15)
    assert not db.find(property="alpha") and not db.find(property="alpha_mean")


def test_shenton_slopes_never_become_measurements(db):
    fits = db.find(property="k", method="axial_heat_flow_regression")
    assert len(fits) == 20 and not db.find(property="k", held=False)
    assert not db.find(property="k", temperature=77)
    for series, values in (
        ("si-xy", [61.0, 83.4, 102.8, 111.9, 118.1]),
        ("si-z", [98.9, 160.5, 176.7, 170.0, 110.5]),
        ("ram-xy", [7.5, 12.9, 16.4, 18.7, 21.4]),
        ("ram-z", [8.0, 14.1, 16.6, 18.2, 22.1]),
    ):
        for t, k in zip(range(20, 101, 20), values, strict=True):
            r = db.get(property="k", temperature=t, condition_id="aa-shenton-" + series)
            assert r.value == r.value_SI == k and r.unit_SI == "W/(m*K)"
            assert r.basis == "fit" and r.specimen_id is r.n is r.reference_K is None
            assert (
                r.history["heat_loads_per_fit"] == 3
                and r.history["sensor_accuracy_K"] == 0.01
            )
            assert (
                r.held
                and "shenton-geometry" in r.holds
                and "reference value" not in r.flags
            )
            assert ("shenton-order" in r.holds) == (
                series.startswith("si-") and t == 100
            )
            assert ("shenton-ram-order" in r.holds) == (
                series.startswith("ram-") and t == 80
            )
            assert ("shenton-ram-20k" in r.holds) == (series == "ram-z" and t == 20)
    assert {r.row_id for r in db.find(hold_id="shenton-order")} == {
        "053adfb0608ec718ccb259a8",
        "85d0e3c078e5b767582bd657",
    }
    assert {r.row_id for r in db.find(hold_id="shenton-ram-order")} == {
        "9dcb5cb786cb1c319d6a1611",
        "18ff4971a5c709a4cfbaa8e9",
    }
    disputed = db.get(hold_id="shenton-ram-20k")
    assert disputed.row_id == "57be35a597853e85d59be44b"
    assert disputed.original["value"] == "8.0"
    assert disputed.history["section_4_1_k_W_per_m_K"] == 7.9
    with pytest.raises(UnsupportedRequest):
        db.evaluate(material="AlSi10Mg", property="k", temperature=20)


def test_reject_changed_pack(monkeypatch):
    original = _load._pack_bytes("_cryogenic/cryogenic.json")
    monkeypatch.setattr(_load, "_pack_bytes", lambda _: original + b" ")
    with pytest.raises(IntegrityError, match="Digest mismatch"):
        cryogenic()
