"""Independent controls for cryogenic and companion results in CuCrZr, IN718 and 316L."""

from __future__ import annotations

import itertools
import json
import math
import os
import subprocess
import sys
from collections import Counter
from dataclasses import replace
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest

# Keep the retired recipe behavior under direct regression tests for migration.
import opensolids as osl
from opensolids import _profiles as historical
from opensolids import observations as obs
from opensolids._profiles import _cryo
from opensolids._profiles._series import observed
from opensolids.cli.main import main
from opensolids.units import UREG
from opensolids.validation import DataIntegrityError

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "src/opensolids/observations/_low_temperature/low_temperature.json"
NIST = "nist-cryo-src:inconel-718"


@pytest.fixture(scope="module")
def db():
    return obs.low_temperature()


def test_offline_rebuild_and_installed_digest_agree(db):
    check = subprocess.run(
        [sys.executable, "tools/low_temperature_observations.py"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert sha256(PACK.read_bytes()).hexdigest() == db.revision
    assert db.revision in check.stdout
    assert "568" in check.stdout and "43 on hold" in check.stdout


@pytest.mark.skipif(
    not os.getenv("OPENSOLIDS_CRYO_RAW"),
    reason="Original figures and tables unavailable",
)
def test_original_low_temperature_sources():
    subprocess.run(
        [
            sys.executable,
            "tools/low_temperature_observations.py",
            "--raw",
            os.environ["OPENSOLIDS_CRYO_RAW"],
        ],
        cwd=ROOT,
        check=True,
    )


def test_distinct_inputs_pins_and_rights(db):
    assert db.pack_id == "low-temperature"
    assert len(db) == 568 and len(db.conditions) == 27 and len(db.sources) == 11
    assert Counter(r.source_id for r in db.find()) == {
        "lt-umezawa": 77,
        "lt-han": 10,
        "lt-ahmad": 6,
        "lt-hust": 156,
        "lt-tobler": 38,
        "lt-ono": 6,
        "lt-ono-2006": 4,
        "lt-niu": 6,
        "lt-kim": 30,
        "lt-weston": 110,
        "lt-weiss": 125,
    }
    assert Counter(r.basis for r in db.find()) == {
        "measured": 74,
        "published_fit": 117,
        "derived": 60,
        "digitized": 207,
        "digitized_fit": 110,
    }
    assert len(db.find(material="CuCrZr")) == 121
    assert len(db.find(material="IN718")) == 445
    assert len(db.find(route="LPBF")) == 155
    assert len(db.find(material="SS316L")) == 2
    assert not db.find(temperature="RT")
    assert len(db.find(held=False)) == 525
    bundled = obs.bundled()
    assert {r.row_id for r in db.find()}.isdisjoint(
        r.row_id for r in obs.cryogenic().find()
    )
    for r in db.find():
        assert (
            r.revision == db.revision
            and r.research_manifest_sha256 is None
            and r.pilot_sha256 is None
        )
        assert r.track == r.pack_id == r.source.track == r.condition.track == db.pack_id
        assert r.review_status == ("hold" if r.held else "observation_only")
        assert r.source.attribution["authors"] and r.source.attribution["license"]
        assert len(r.source.sha256) == 64 and r.source.doi.startswith("10.")
        assert r.source.url.startswith("https://") and r.locator and r.history
        assert r.T_K is not None and r.value_SI is not None
        assert r.temperature_kind == "numeric"
        assert bundled.get(r.row_id).original == r.original
        assert r.split_block == r.source_id
        data = json.loads(json.dumps(r.as_dict(), allow_nan=False))
        data["history"].clear()
        assert r.history
        with pytest.raises(TypeError):
            r.history["status"] = "changed"
    with pytest.raises(obs.UnsupportedRequest):
        db.evaluate(property="k")


def test_rolled_plate_thermal_marker_sequence_and_limits(db):
    rows = db.find(source_id="lt-umezawa", property="k")
    assert len(rows) == 41
    assert [(r.T_K, r.value) for r in rows[::10]] == [
        (4.47, 23.6),
        (7.27, 45.2),
        (12.3, 81.1),
        (24.5, 163),
        (55.2, 292),
    ]
    assert all(a.T_K < b.T_K for a, b in itertools.pairwise(rows))
    for r in rows:
        assert r.condition_id == "lt-cucrzr-cr20"
        assert r.basis == "digitized" and r.method == "steady_state"
        assert "approximate test temperature" in r.flags
        assert r.history["reading_allowance"] == {
            "pixels": 3,
            "temperature_pct": 7,
            "value_pct": 8,
        }
        assert 3.5 < r.T_K * 0.93 < r.T_K * 1.07 < 60
        assert r.uncertainty is None and "Fig. 7" in r.locator
        result = historical.get("CuCrZr").estimate("k", r.T_K, source=r.source_id)
        assert result.row_ids == (r.row_id,) and result.value == r.value
    assert not db.find(source_id="lt-umezawa", property="k", temperature=77)
    assert not db.find(source_id="lt-umezawa", property="k", route="LPBF")


@pytest.mark.parametrize(
    ("reduction", "yield_MPa"),
    [
        (20, (660, 570, 490)),
        (40, (685, 580, 505)),
        (60, (675, 585, 510)),
    ],
)
def test_no_pooling_of_rolled_plate_symbols(db, reduction, yield_MPa):
    cid = f"lt-cucrzr-cr{reduction}"
    for T, proof in zip((4, 77, 293), yield_MPa, strict=True):
        rows = {r.property: r for r in db.find(condition_id=cid, temperature=T)}
        assert len(rows) == 4
        assert proof == rows["sigma_y"].value < rows["sigma_uts"].value
        assert rows["sigma_y"].history["offset_pct"] == 0.2
        for r in rows.values():
            assert r.n is None and r.uncertainty is None
            assert r.basis == "digitized"
            assert r.history["loading"] == "along rolling direction"
            assert r.history["reading_allowance"]["value"] == (
                10 if r.unit == "MPa" else 2
            )
            if r.unit == "%":
                assert r.value_SI == float(Decimal(r.original["value"]) / 100)
    if reduction != 20:
        assert not db.find(condition_id=cid, property="k")


def test_formed_conductor_never_supplies_a_thermal_point(db):
    rows = {r.property: r for r in db.find(source_id="lt-han", temperature=77)}
    assert {k: r.value_SI for k, r in rows.items()} == {
        "E": 134e9,
        "sigma_y": 655e6,
        "sigma_uts": 708e6,
        "reduction_of_area": 0.53,
        "electrical_conductivity": 179510000,
    }
    assert rows["E"].method == "tensile_unload_reload"
    assert "offset unspecified in table" in rows["sigma_y"].flags
    ec = rows["electrical_conductivity"]
    assert ec.unit == "% IACS" and ec.unit_SI == "S/m"
    assert ec.uncertainty_SI == 580000 and ec.uncertainty == 1
    assert all(
        "approximate test temperature" in r.flags
        for r in db.find(source_id="lt-han", temperature=295)
    )
    assert not db.find(property="k", source_id="lt-han")
    copper = historical.get("CuCrZr")
    assert copper.E(77, units="GPa") == 134
    assert copper.sigma_y(77, units="MPa") == 655
    result = copper.estimate("sigma_y", 77, source="lt-umezawa")
    assert result.value == 570e6 and result.source.identifier == "lt-umezawa"
    for t in (76, 77.1, 100, 294.99, 295.1, 298.15):
        with pytest.raises(osl.NoEstimateError):
            copper.estimate("E", t, source="lt-han")


def test_718_age_hardened_transport_and_all_review_holds(db):
    (group,) = db.discover(source_id="lt-hust")
    assert (
        len(group.temperatures_K) == 39
        and group.temperatures_K[0] == 7
        and group.temperatures_K[-1] == 280
    )
    assert len(group.row_ids) == 156 and group.held_count == 39
    assert not db.find(source_id="lt-hust", temperature=77)
    assert not db.find(held=False, property="thermopower")
    assert len(db.find(hold_id="lt-thermopower")) == 39
    for t in group.temperatures_K:
        values = {r.property: r for r in db.find(source_id="lt-hust", temperature=t)}
        k = values["k"]
        rho = values["electrical_resistivity"]
        lorenz = values["lorenz_number"]
        power = values["thermopower"]
        assert k.basis == rho.basis == power.basis == "published_fit"
        assert lorenz.basis == "derived"
        assert power.held and "lt-thermopower" in power.holds
        assert power.unit_SI == "V/K" and power.value_SI == pytest.approx(
            power.value * 1e-6, rel=1e-14
        )
        assert not any(r.held for r in (k, rho, lorenz))
        assert all(
            "printed resistivity equation mismatch" in r.flags for r in (rho, lorenz)
        )
        assert lorenz.unit_SI == "V^2/K^2" and rho.unit_SI == "ohm*m"
        # Independent check using rounded printed values (largest mismatch <0.47%).
        assert lorenz.value_SI == pytest.approx(
            k.value_SI * rho.value_SI / t, rel=0.0047
        )
        if t == 65:
            assert k.value == 5.86 and "fit coefficient rounding" in k.flags
        if t == 20:
            assert (
                k.value == 2.4
                and rho.value_SI == 1.077e-6
                and lorenz.value_SI == 1.29e-7
            )
        trace = historical.get("IN718").estimate("k", t, source="lt-hust")
        assert trace.row_ids == (k.row_id,) and trace.input_basis == ("published_fit",)


def test_elastic_relations_and_dynamic_only(db):
    (group,) = db.discover(source_id="lt-weston")
    assert len(group.temperatures_K) == 22
    metal = historical.get("IN718")
    for t in group.temperatures_K:
        rows = db.find(source_id="lt-weston", temperature=t)
        for r in rows:
            assert r.basis == "digitized_fit" and r.method == "dynamic_ultrasonic"
            assert r.history["frequency_MHz"] == 10
            assert "temperature on reading grid" in r.flags
            assert r.uncertainty is None and r.n is None
        v = {r.property: r.value for r in rows}
        e, nu, g, b, c = [
            v[k]
            for k in (
                "E",
                "nu",
                "shear_modulus",
                "bulk_modulus",
                "longitudinal_modulus",
            )
        ]
        # Five curves traced independently. Allow their printed chart resolution in GPa.
        assert e == pytest.approx(2 * g * (1 + nu), abs=0.3)
        assert e == pytest.approx(3 * b * (1 - 2 * nu), abs=0.3)
        assert c == pytest.approx(b + 4 * g / 3, abs=0.5)
        assert metal.estimate("E_dynamic", t, units="GPa").value == e
        assert metal.estimate("nu_dynamic", t).value == nu
    assert metal.estimate("E_dynamic", 77).value == 210e9
    assert metal.estimate("nu_dynamic", 77).value == 0.2969
    assert metal.estimate("E_dynamic", 75).basis_K == (70, 77)
    for name in ("IN718", "IN718 AM"):
        profile = historical.get(name)
        for key in ("nu", "E"):
            with pytest.raises(osl.NoEstimateError):
                profile.estimate(key, 77)
        for key in ("nu_dynamic", "E_dynamic"):
            assert bool(profile.estimate(key, 77).proxy) == name.endswith("AM")
    for key in ("nu", "E"):
        with pytest.raises(DataIntegrityError, match="dynamic"):
            observed(
                obs.low_temperature, ("lt-in718-hot-rolled",), key, (77,), "bad", "bad"
            )
    with pytest.raises(DataIntegrityError, match="dynamic"):
        observed(
            obs.low_temperature, ("lt-cucrzr-21017",), "E_dynamic", (77,), "bad", "bad"
        )
    _, ratio = _cryo.nickel_dynamic()
    with pytest.raises(DataIntegrityError):
        replace(ratio, values=(0.5,) * len(ratio.values))


@pytest.mark.parametrize(
    ("t", "proof", "ultimate"),
    [
        (4, (1.371, 1.445), (1.802, 1.830)),
        (76, (1.326, 1.359), (1.649, 1.649)),
        (295, (1.165, 1.178), (1.391, 1.396, 1.425)),
    ],
)
def test_forged_coupon_means_keep_repeats_and_exclude_blank(db, t, proof, ultimate):
    for key, expected in (("sigma_y", proof), ("sigma_uts", ultimate)):
        trace = historical.get("IN718").estimate(key, t, units="MPa")
        rows = trace.records()
        assert tuple(r.value for r in rows) == expected
        assert len({r.specimen_id for r in rows}) == len(expected)
        assert all(
            r.n == 1 and r.T_K == t and r.condition.orientation == "transverse"
            for r in rows
        )
        assert trace.value == pytest.approx(
            1000 * math.fsum(expected) / len(expected), rel=1e-14
        )
        assert (
            not trace.proxy
            and trace.method == "point"
            and trace.origin == "observation_mean"
        )
        if key == "sigma_y" and t == 76:
            assert trace.value == 1342.5
            assert all(
                "conflicting secondary unit on group mean" in r.flags for r in rows
            )
        if key == "sigma_y" and t == 295:
            assert {r.history["group_row"] for r in rows} == {1, 3}
            assert not db.find(specimen_id="Tobler-T1-295K-2", property=key)
        with pytest.raises(obs.AmbiguousObservation):
            db.get(source_id="lt-tobler", temperature=t, property=key)


def test_strength_support_is_exact_and_preserves_native_units(db):
    T = UREG.Quantity(-195, "degC")
    printed = historical.get("IN718 AM")
    record = db.get(property="sigma_y", temperature=T, route="LP-DED")
    assert record.T_K == 78.15
    assert record.original["temperature"] == "-195"
    assert record.original["temperature_unit"] == "degC"
    assert record.basis == "digitized" and record.uncertainty is None
    assert record.history["reading_allowance"] == {"unit": "MPa", "value": 15}
    assert record.condition.state == "Heat treated"
    assert record.value_SI == 1.27e9
    assert printed.estimate("sigma_y", T).row_ids == (record.row_id,)
    assert printed.estimate("sigma_uts", T).value == 1.66e9
    assert printed.estimate("sigma_y", 298.15).source.identifier == "lt-ahmad"
    assert printed.estimate("sigma_y", 923.15).source.route == "LPBF"
    assert db.get(property="elongation", temperature=T, route="LP-DED").value_SI == 0.21
    for side in (-math.inf, math.inf):
        for t in (
            math.nextafter(78.15, side),
            UREG.Quantity(math.nextafter(-195, side), "degC"),
        ):
            assert not db.find(route="LP-DED", temperature=t)
            with pytest.raises(osl.NoEstimateError):
                printed.sigma_y(t)
    for name, absent in (
        ("IN718", (4.2, 76.9, 78.15, 298.15)),
        ("IN718 AM", (4, 76, 77, 295)),
        ("CuCrZr", (4.2, 76, 78.15, 298.15)),
        ("CuCrZr AM", (4, 76, 77.1, 78.15)),
    ):
        profile = historical.get(name)
        for key in ("sigma_y", "sigma_uts"):
            for t in absent:
                with pytest.raises(osl.NoEstimateError):
                    profile.estimate(key, t)
                assert key not in profile.available_properties(t)
    with pytest.warns(osl.EstimateWarning, match="approximate chart"):
        assert printed.sigma_y(78.15, units="MPa") == 1270


def test_strength_cannot_be_repackaged_as_a_proxy_or_silently_reweighted():
    y, uts = _cryo.wrought_strength()
    for s in (y, uts, *_cryo.deposited_strength(), *_cryo.hot_forging_strength()):
        for edit in (
            {"proxy": "fallback"},
            {"room": True},
            {"revision": "0" * 64},
            {"source": replace(s.source, test_method="unknown")},
            {"source": replace(s.source, identifier="other")},
            {"row_ids": ()},
            {"origin": "model"},
        ):
            with pytest.raises(DataIntegrityError):
                replace(s, **edit)
    with pytest.raises(DataIntegrityError):
        replace(uts, row_ids=(*uts.row_ids[:-1], uts.row_ids[-1][:2]))
    with pytest.raises(DataIntegrityError):
        replace(y, row_ids=(y.row_ids[0][:1], *y.row_ids[1:]))
    with pytest.raises(DataIntegrityError):
        list(
            _cryo._strength(
                "lt-in718-forged-transverse",
                (4, 76, 295),
                ((2, 2, 3), (2, 2, 3)),
                "forging",
                "bad",
            )
        )


@pytest.mark.parametrize(
    ("source", "bounds", "k20", "k77"),
    [
        ("vonka-x", (5, 293.15), 104, 246),
        ("vonka-h", (6, 285), 123, 268),
        ("vonka-a", (6, 293.15), 26.8, 70.3),
    ],
)
def test_sheet_profiles_are_estimates_with_disjoint_treatment_and_bounded_support(
    source, bounds, k20, k77
):
    for name in ("CuCrZr", "CuCrZr AM"):
        m = historical.get(name)
        for t, y in ((20, k20), (77, k77)):
            trace = m.estimate("k", t, source=source)
            assert trace.value == y and trace.units == "W/(m*K)"
            assert (
                trace.input_basis == ("chart_estimate",)
                and trace.origin == "chart_estimate"
            )
            assert trace.records() == () and not trace.row_ids
            assert trace.source.route == "wrought" and trace.source.identifier == source
            assert bool(trace.proxy) == name.endswith("AM")
            assert "chart estimate" in repr(trace)
        lo, hi = bounds
        grid = m.sweep(
            "k",
            [math.nextafter(lo, -math.inf), lo, hi, math.nextafter(hi, math.inf)],
            source=source,
            missing="none",
        )
        assert grid[0] is grid[-1] is None and grid[1] and grid[2]
        mid = m.estimate("k", 73.5, source=source)
        assert mid.basis_K == (70, 77) and mid.value == pytest.approx(
            sum(mid.input_values) / 2
        )
        with pytest.warns(osl.EstimateWarning, match="approximate chart"):
            values = m.k(np.array([[20, 77]]), source=source, units="kW/(m*K)")
        np.testing.assert_allclose(values, np.array([[k20, k77]]) / 1000, rtol=1e-14)


def test_defaults_and_explicit_choice_are_different_operations():
    copper = historical.get("CuCrZr")
    printed = historical.get("CuCrZr AM")
    assert copper.estimate("k", 4.99).source.identifier == "lt-umezawa"
    assert copper.estimate("k", 5).source.identifier == "vonka-x"
    assert copper.estimate("k", 77).value == 246
    assert not printed.estimate("k", 298.15).proxy
    assert not printed.estimate("k", 77).proxy
    assert printed.estimate("k", 77).source.identifier == "lt-kim"
    assert printed.estimate("k", 5).proxy and not printed.estimate("k", 5).row_ids
    with pytest.warns(osl.EstimateWarning, match="source changes"):
        v = printed.k([4.47, 5, 77])
    np.testing.assert_allclose(v, [23.6, 27.6, 258.3])
    for key in ("k", "cp", "rho", "E", "nu", "alpha", "eps_th"):
        for m in (copper, printed):
            with pytest.raises(osl.NoEstimateError):
                m.estimate(key, 4)
    for m in (historical.get("IN718"), historical.get("IN718 AM")):
        for t in (6, 7, 20, 77, 275):
            trace = m.estimate("k", t, source=NIST)
            if m.name.endswith("AM") and t < 181:
                assert m.estimate("k", t).source.identifier == "lt-weiss"
            else:
                assert m.estimate("k", t) == trace
            assert trace.source.identifier == NIST
            assert bool(trace.proxy) == m.name.endswith("AM")
            assert trace.value == pytest.approx(
                osl.evaluate("in718-nist", "k", t, purpose="reference").value
            )
        assert m.estimate("k", 280).source.identifier == "lt-hust"
        trace = m.estimate("k", 77, source="lt-hust")
        assert trace.method == "linear" and trace.basis_K == (75, 80)
        assert trace.value == pytest.approx(6.362)
        assert [r.T_K for r in trace.records()] == [75, 80]
        for t in (6, 281):
            with pytest.raises(osl.NoEstimateError):
                m.estimate("k", t, source="lt-hust")
        with pytest.raises(osl.NoEstimateError):
            m.k(4, source=NIST)
    with pytest.raises(osl.NoEstimateError):
        historical.get("IN718").k(4)


def test_low_temperature_cli_discovery_hold_and_no_proxy(capsys):
    def run(*args):
        assert main(list(args)) == 0
        out = capsys.readouterr()
        assert not out.err
        return json.loads(out.out)

    query = ("get", "obs:lt-cucrzr-lpbf-da", "--property", "k", "--temperature", "77")
    direct = run(*query)
    assert direct["value"] == 258.3 and not direct["proxy"]
    assert direct["source"]["identifier"] == "lt-kim" and direct["input_basis"] == [
        "derived"
    ]
    assert main([*query, "--source", "vonka-x"]) == 2
    assert json.loads(capsys.readouterr().err)["error"] == "MaterialUnavailableError"
    assert main(["get", "CuCrZr AM", "--property", "k", "--temperature", "77"]) == 2
    assert json.loads(capsys.readouterr().err)["error"] == "AmbiguousMaterialError"
    (group,) = run(
        "observations",
        "--low-temperature",
        "--discover",
        "--condition-id",
        "lt-in718-lp-ded",
        "--temperature",
        "-195",
        "--temperature-unit",
        "degC",
        "--property",
        "sigma_y",
    )
    assert group["pack_id"] == "low-temperature" and group["temperatures_K"] == [78.15]
    (held,) = run(
        "observations",
        "--low-temperature",
        "--discover",
        "--held",
        "--property",
        "thermopower",
    )
    assert held["held_count"] == 39 and held["properties"] == ["thermopower"]
    with pytest.raises(SystemExit):
        main(["observations", "--low-temperature", "--cryogenic"])


@pytest.mark.parametrize(
    ("code", "alias", "name", "k20", "k77", "ys", "ys_err", "uts", "uts_err"),
    [
        ("ab", "AB", "as-built", 20.7, 53.3, 182, 5, 338, 2),
        ("sa", "SA", "solution annealed", 301.7, 401.7, 100, 10, 310, 6),
        ("saa", "SA+A", "solution + aged", 332.1, 414.4, 114, 2, 311, 7),
        ("da", "DA", "direct aged", 124.8, 258.3, 412, 15, 591, 5),
    ],
)
def test_lpbf_treatment_profiles_match_blocks_and_bars_without_merging_specimens(
    db, code, alias, name, k20, k77, ys, ys_err, uts, uts_err
):
    m = historical.get("CuCrZr " + name)
    assert (
        m
        is historical.get("CuCr1Zr LPBF " + alias)
        is historical.get("CuCrZr AM " + alias)
    )
    assert m.process == "AM" and set(m.available_properties(77)) == {
        "k",
        "sigma_y",
        "sigma_uts",
    }
    cid = "lt-cucrzr-lpbf-" + code
    block = cid + "-k"
    for c in (cid, block):
        study = db.conditions[c]
        assert study.state == db.conditions[cid].state
        assert study.route == "LPBF" and study.orientation == "unknown"
        assert study.reported_material == "CuCr1Zr" and "CW106C" in study.details
    assert len(db.find(condition_id=cid)) == 2
    assert len(db.find(condition_id=block)) == (8 if code == "da" else 4)
    for key, v, error in (
        ("k", k77, None),
        ("sigma_y", ys, ys_err),
        ("sigma_uts", uts, uts_err),
    ):
        trace = m.estimate(key, 77, source="lt-kim")
        (r,) = trace.records()
        assert not trace.proxy and trace.row_ids == (r.row_id,)
        assert (
            r.source_id == "lt-kim"
            and not r.held
            and r.value == v
            and r.uncertainty == error
        )
        assert (
            trace.value == r.value_SI
            and r.T_K == 77
            and r.history["treatment_code"] == alias
        )
        assert (
            r.history["porosity_mean_pct"] == 5.3
            and r.history["build_orientation"] == "unreported"
        )
        if key == "k":
            assert r.basis == "derived" and r.condition_id == block and r.n is None
            assert trace.value == v and r.history["block_mm"] == (25, 25, 50)
            assert "Table 5" in r.locator and r.original["temperature"] == "77"
        else:
            assert r.basis == "measured" and r.condition_id == cid and r.n == 3
            assert r.history["gauge_length_mm"] == 25 and r.statistic == "mean"
            assert "offset_pct" not in r.history and r.value_SI == v * 1e6
            assert (
                "Table 4" in r.locator
                and "unspecified" in r.original["uncertainty_kind"]
            )
            assert r.uncertainty_SI == error * 1e6
            for t in (20, math.nextafter(77, 0), math.nextafter(77, 78), 90):
                with pytest.raises(osl.NoEstimateError):
                    m.estimate(key, t)
    assert m.k(20) == k20
    interpolated = m.estimate("k", 58.5)
    assert interpolated.basis_K == (40, 77) and interpolated.method == "linear"
    assert interpolated.value == pytest.approx((m.k(40) + k77) / 2)
    assert {r.condition_id for r in interpolated.records()} == {block}
    lo, hi = (8, 293) if code == "da" else (20, 90)
    assert m.k(lo) > 0 and m.k(hi) > 0
    for t in (math.nextafter(lo, 0), math.nextafter(hi, 300), 298.15):
        with pytest.raises(osl.NoEstimateError):
            m.k(t)
    with pytest.raises(osl.NoEstimateError):
        m.k(77, source="vonka-x")


def test_generic_lpbf_prioritizes_one_treatment_and_preserves_temperature_support(db):
    printed = historical.get("CuCrZr AM")
    assert printed is historical.get("CuCrZr LPBF") is historical.get("CuCr1Zr AM")
    da = historical.get("CuCrZr direct aged")
    for t in (8, 20, 40, 58.5, 77, 90, 111, 200, 291, 293):
        for k, r in da.at(t).items():
            p = printed.estimate(k, t)
            assert p.row_ids == r.row_ids and p.value == r.value and not p.proxy
            assert p.source.route == "LPBF" and "500 °C" in p.source.condition
    assert printed.k(8) == 51.7 and printed.k(293) == 347.8
    assert (
        len(db.find(material="CuCrZr", route="LPBF", property="k", temperature=293))
        == 1
    )
    assert not db.find(condition_id="lt-cucrzr-lpbf-sa-k", temperature=293)
    assert printed.estimate("k", math.nextafter(8, 0)).proxy
    with pytest.raises(osl.NoEstimateError):
        printed.k(math.nextafter(8, 0), source="lt-kim")
    with pytest.raises(osl.NoEstimateError):
        historical.get("CuCrZr").k(77, source="lt-kim")


def test_316l_cold_strength_is_separate_from_316_and_conventional_product(db):
    steel = historical.get("316L AM")
    for prop, value, error in [("sigma_y", 753, 20), ("sigma_uts", 1103, 45)]:
        trace = steel.estimate(prop, 77, units="MPa")
        (r,) = trace.records()
        assert r.condition_id == "lt-316l-lpbf-ab" and r.source_id == "lt-kim"
        assert (
            r.condition.reported_material == "STS 316L"
            and r.history["porosity_mean_pct"] == 2.8
        )
        assert not trace.proxy and trace.value == value and r.uncertainty == error
        assert (
            r.n == 3
            and r.statistic == "mean"
            and "unspecified" in r.original["uncertainty_kind"]
        )
        if prop == "sigma_y":
            assert r.history["offset_pct"] == 0.2
        for m in ("316", "316L"):
            with pytest.raises(osl.NoEstimateError):
                historical.get(m).estimate(prop, 77)
        with pytest.raises(osl.NoEstimateError):
            steel.estimate(prop, 77.1)
    assert not db.find(material="SS316") and not db.find(
        material="SS316L", property="k"
    )


def test_tobler_fracture_toughness_stays_in_observations_with_geometry_flags(db):
    rows = db.find(property="fracture_toughness")
    assert len(rows) == len({r.specimen_id for r in rows}) == 11
    assert Counter(r.T_K for r in rows) == {4: 3, 76: 3, 195: 2, 295: 3}
    assert {r.specimen_id for r in db.find(hold_id="lt-tobler-geometry")} == {
        "2",
        "8",
        "9",
        "14",
    }
    assert {
        r.specimen_id: r.value
        for r in db.find(property="fracture_toughness", temperature=4, held=False)
    } == {"13": 119, "15": 114}
    for r in rows:
        assert (
            r.source_id == "lt-tobler" and r.condition_id == "lt-in718-forged-compact"
        )
        assert (
            r.method == "compact_tension"
            and r.n == 1
            and r.statistic == "individual test"
        )
        assert r.unit == "MPa*m^0.5" and r.value_SI == r.value * 1e6
        assert r.held == (r.history["a_over_W"] > 0.55)
        assert r.history["orientation"] == "TS" and r.history["thickness_mm"] == 25.4
        assert "Table 2" in r.locator and r.uncertainty is None
    for key in ("IN718", "IN718 AM"):
        assert "fracture_toughness" not in historical.get(key).describe()["properties"]


@pytest.mark.parametrize(
    ("temp", "proof", "ultimate"),
    [(4, 1414, 1822), (77, 1327, 1640), (293, 1174, 1369)],
)
def test_ono_hot_forging_keeps_exact_stresses_and_a_separate_panel(
    db, temp, proof, ultimate
):
    profile = historical.get("IN718")
    for key, value in (("sigma_y", proof), ("sigma_uts", ultimate)):
        result = profile.estimate(key, temp, source="lt-ono", units="MPa")
        (row,) = result.records()
        assert row.condition_id == "lt-in718-hot-forged" and row.T_K == temp
        assert row.value == result.value == value and row.value_SI == value * 1e6
        assert row.history["initial_strain_rate_per_s"] == 0.00024
        assert (
            row.history["aging_K"] == (993, 898)
            and row.history["aging_s_each"] == 28800
        )
        assert row.history["gauge_length_mm"] == 35
        assert row.history.get("offset_pct") == (0.2 if key == "sigma_y" else None)
        assert (
            row.condition.orientation == "unknown"
            and row.n is None
            and row.uncertainty is None
        )
        assert (
            not result.proxy
            and result.origin == "observation"
            and result.method == "point"
        )
        assert profile.estimate(key, temp).source.identifier == (
            "lt-tobler" if temp == 4 else "lt-ono"
        )
        if temp == 4:
            assert len(db.find(route="forged", property=key, temperature=temp)) == 3
        else:
            with pytest.raises(osl.NoEstimateError):
                profile.estimate(key, temp, source="lt-tobler")
        with pytest.raises(osl.NoEstimateError):
            historical.get("IN718 AM").estimate(key, temp, source="lt-ono")
        for t in (76.5, math.nextafter(temp, 0), math.nextafter(temp, math.inf)):
            with pytest.raises(osl.NoEstimateError):
                profile.estimate(key, t, source="lt-ono")
    assert not db.find(source_id="lt-ono", temperature=76)


def test_ono_20k_keeps_only_new_averages_and_never_borrows_for_printed_alloy(db):
    source = "lt-ono-2006"
    expected = {
        "sigma_y": (1432, "MPa", 1432e6),
        "sigma_uts": (1820, "MPa", 1820e6),
        "elongation": (16, "%", 0.16),
        "reduction_of_area": (15, "%", 0.15),
    }
    rows = db.find(source_id=source)
    assert len(rows) == 4
    assert {r.property: (r.value, r.unit, r.value_SI) for r in rows} == expected
    for r in rows:
        assert r.T_K == 20 and r.condition_id == "lt-in718-ams5663-20k"
        assert r.condition.material == "IN718" and r.condition.route == "forged"
        assert r.condition.orientation == "unknown" and r.n is None
        assert r.statistic == "reported mean" and r.uncertainty is None and not r.held
        assert r.history["excluded_shared_temperatures_K"] == (4, 77, 293)
        assert r.history["specification"] == "AMS 5663"
        assert r.history["solution_treatment_K"] == 1233 and "aging_K" not in r.history
        assert r.history.get("offset_pct") == (0.2 if r.property == "sigma_y" else None)
        assert r.source.doi == "10.14822/kjsass.54.632_259" and "Table 1" in r.locator
    metal = historical.get("IN718")
    for key in ("sigma_y", "sigma_uts"):
        point = metal.estimate(key, 20, units="MPa")
        assert point.value == expected[key][0] and point.source.identifier == source
        assert point.method == "point" and not point.proxy
        (r,) = point.records()
        assert r.source_id == source and r.value == point.value
        assert metal.estimate(key, 20, source=source).value == expected[key][2]
        for t in (math.nextafter(20, 0), math.nextafter(20, math.inf), 15, 30):
            with pytest.raises(osl.NoEstimateError):
                metal.estimate(key, t)
        for t in (4, 77, 293):
            with pytest.raises(osl.NoEstimateError):
                metal.estimate(key, t, source=source)
        for name in ("IN718 AM", "IN718 LPBF aged"):
            with pytest.raises(osl.NoEstimateError):
                historical.get(name).estimate(key, 20)


def test_drawn_wires_are_separate_specimen_histories_and_keep_error_units(db):
    for code, strain, values, errors in (
        ("CCZL", 1.10, (131, 711, 744), (2, 4, 7.8)),
        ("CCZS", 3.97, (140, 642, 750), (2, 16, 12)),
    ):
        items = db.find(condition_id="lt-cucrzr-" + code.lower())
        assert len(items) == 3
        by_prop = {r.property: r for r in items}
        for prop, v, error in zip(
            ("E", "sigma_y", "sigma_uts"), values, errors, strict=True
        ):
            row = by_prop[prop]
            assert row.source_id == "lt-niu" and row.T_K == 77 and row.n is None
            assert (
                row.value == v
                and row.uncertainty == error
                and "unspecified" in row.original["uncertainty_kind"]
            )
            assert (
                row.history["wire"] == code
                and row.history["drawing_true_strain"] == strain
            )
            assert row.history["unload_reload_strain_pct"] == 1.5
            assert row.value_SI == (1e9 if prop == "E" else 1e6) * v
            assert row.uncertainty_SI == (1e9 if prop == "E" else 1e6) * error
            assert ("exact aging duration unresolved" in row.flags) == (code == "CCZS")
            assert (row.method == "tensile_unload_reload") == (prop == "E")
            assert (
                historical.get("CuCrZr").estimate(prop, 77).source.identifier
                == "lt-han"
            )
    assert not db.find(source_id="lt-niu", property="k")


@pytest.mark.parametrize(
    ("key", "lo", "hi", "unit", "expected", "basis"),
    [
        (
            "k",
            3.38,
            181,
            "W/(m*K)",
            5.37 + (6.06 - 5.37) * (77 - 60.4) / (77.5 - 60.4),
            (60.4, 77.5),
        ),
        (
            "cp",
            3.55,
            270,
            "J/(kg*K)",
            177 + (207 - 177) * (77 - 76.6) / (85.7 - 76.6),
            (76.6, 85.7),
        ),
        ("eps_th", 4, 300, "1", -0.00215, (77,)),
    ],
)
def test_printed_718_replays_one_aged_slm_build_without_bulk_substitution(
    db, key, lo, hi, unit, expected, basis
):
    aged = historical.get("IN718 LPBF aged")
    assert historical.get("IN718 CryoMaK") is historical.get("718 SLM aged") is aged
    printed = historical.get("IN718 AM")
    result = aged.estimate(key, 77)
    assert result.basis_K == basis and result.units == unit
    assert result.source.identifier == "lt-weiss" and not result.proxy
    assert result.source.route == "LPBF" and result.source.material == "IN718"
    assert result.input_basis == ("digitized",) * len(basis)
    assert "chart estimate" in repr(result)
    assert result.value == pytest.approx(expected, rel=2e-14)
    assert printed.estimate(key, 77).row_ids == result.row_ids
    assert printed.estimate(key, 77, source="lt-weiss").row_ids == result.row_ids
    assert historical.get("IN718").estimate(key, 77).source.identifier != "lt-weiss"
    points = result.records()
    assert tuple(p.T_K for p in points) == basis
    assert all(not r.held and r.condition.route == "LPBF" for r in points)
    assert all(p.history["age_C_h"] == ((720, 8), (620, 8)) for p in points)
    assert all(p.history["solution_C_h"] == (980, 1) for p in points)
    assert all(
        p.condition.orientation == ("unknown" if key == "cp" else "x") for p in points
    )
    assert all(
        p.uncertainty is None and p.history["reading_allowance"]["pixels"] == 2
        for p in points
    )
    if key in ("k", "cp"):
        assert not db.find(property=key, temperature=77, source_id="lt-weiss")
        assert (
            osl.coverage("IN718 AM", property_key=key, temperature=77)["properties"][
                key
            ]["status"]
            == "temperature_unavailable"
        )
    for at in (lo, hi):
        assert aged.estimate(key, at).method == "point"
    for outside in (math.nextafter(lo, 0), math.nextafter(hi, math.inf)):
        with pytest.raises(osl.NoEstimateError):
            aged.estimate(key, outside)
        with pytest.raises(osl.NoEstimateError):
            printed.estimate(key, outside, source="lt-weiss")
    with pytest.warns(osl.EstimateWarning, match="chart readings"):
        assert getattr(aged, key)(77) == result.value


def test_weiss_markers_units_and_separate_strain_zeros(db):
    metal = historical.get("IN718 AM")
    aged = historical.get("IN718 LPBF aged")
    assert set(aged.available_properties()) == {"cp", "eps_th", "k"}
    assert aged.at(3.23) == {} and set(aged.at(182)) == {"cp", "eps_th"}
    assert set(aged.at(271)) == {"eps_th"}
    assert (
        metal.estimate("k", 182).proxy
        and metal.estimate("k", 182).source.identifier == NIST
    )
    assert (
        metal.estimate("cp", 271).proxy
        and metal.estimate("cp", 271).source.identifier == "snp-718"
    )
    assert aged.estimate("cp", 76.6).value == 177
    assert aged.estimate("cp", 76.6, units="J/(g*K)").value == 0.177
    assert aged.estimate("eps_th", 77, units="ppm").value == -2150
    zero = aged.estimate("eps_th", 290)
    assert (
        zero.value == 0 and zero.reference_K == 290 and zero.input_basis == ("derived",)
    )
    assert zero.records()[0].statistic == "zero by definition"
    assert metal.estimate("eps_th", 293).value == pytest.approx(36e-6)
    earlier = metal.estimate("eps_th", 293, source=NIST)
    assert earlier.reference_K == 293 and earlier.proxy
    assert earlier == metal.estimate(
        "eps_th", UREG.Quantity(19.85, "degC"), source=NIST
    )
    rows = db.find(source_id="lt-weiss", property="eps_th")
    assert len(rows) == 26 and all(
        r.reference_K == 290 and r.expansion_kind == "axial strain" for r in rows
    )
    assert all(r.value_SI == pytest.approx(r.value / 1e6) for r in rows)
    assert not db.find(source_id="lt-weiss", property="alpha")
    assert not db.find(
        source_id="lt-weiss", orientation="z", property="eps_th", temperature=110
    )
    assert {r.condition.orientation: r.value for r in rows if r.T_K == 77} == {
        "x": -2150,
        "z": -2110,
    }
    cell = osl.coverage("IN718 AM", property_key="eps_th", temperature=77)[
        "properties"
    ]["eps_th"]
    assert (
        cell["status"] == "observations_only" and cell["observations"]["matching"] == 2
    )
    assert not cell["reference_ids"]


def test_weiss_four_probe_measurements_retain_direction_and_plot_limits(db):
    source = db.sources["lt-weiss"]
    assert (
        source.doi == "10.1088/1757-899X/1302/1/012005" and "CC BY 4.0" in source.rights
    )
    electrical = db.find(source_id="lt-weiss", property="electrical_conductivity")
    assert len(electrical) == 40
    assert {r.condition.orientation: r.value_SI for r in electrical if r.T_K == 77} == {
        "x": 1070000,
        "z": 1058000,
    }
    assert all(
        r.unit == r.unit_SI == "S/m"
        and r.method == "four_probe_electrical"
        and r.value == r.value_SI
        for r in electrical
    )
    assert len({r.T_K for r in electrical}) == 20
    heat = db.find(source_id="lt-weiss", property="k")
    assert len(heat) == 22 and all(
        r.condition.orientation == "x" and r.method == "four_probe_thermal"
        for r in heat
    )
    assert [(r.T_K, r.value) for r in heat[:4]] == [
        (2.61, 0.154),
        (2.87, 0.166),
        (3.23, 0.198),
        (3.38, 0.213),
    ]
    assert all(
        ("below approximate 4 K method description" in r.flags) == (r.T_K < 4)
        for r in heat
    )
    assert not db.find(source_id="lt-weiss", property="sigma_y")
    assert not db.find(source_id="lt-weiss", route="LP-DED")
    assert not db.find(source_id="lt-weiss", held=True)
