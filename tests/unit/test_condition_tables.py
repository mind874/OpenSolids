"""Independent control cells for the processing studies, transcribed from HTML tables."""

from __future__ import annotations

import csv
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest

import opensolids as osl
from opensolids.units import UREG

Q = UREG.Quantity


def rows(src, filename=None):
    file = (
        Path(__file__).resolve().parents[1] / "fixtures" / ((filename or src) + ".csv")
    )
    raw = file.read_bytes().replace(b"\r\n", b"\n")
    digest = sha256(raw).hexdigest()
    conditions = osl.conditions(source=src)
    assert conditions
    for c in conditions:
        for d in osl.get(c.id).datasets:
            assert d.source_sha256 == digest
            assert "Normalized numerical cells" in d.source_hash_basis
    return list(csv.DictReader(raw.decode().splitlines()))


def test_yilmaz_archimedes_and_xrm_are_distinct():
    cells = rows("yilmaz-6061")
    assert len(cells) == 5
    names = ("ab", "da", "annealed", "t6", "hip")
    for suffix, row in zip(names, cells, strict=True):
        m = osl.get(
            "table:yilmaz-6061" if suffix == "t6" else "study:yilmaz-6061-" + suffix
        )
        assert m.identity.state.lower() == row["condition"].lower().replace("-", " ")
        assert m.identity.porosity == pytest.approx(float(row["porosity_pct"]) / 100)
        assert m.identity.relative_density == pytest.approx(
            float(row["relative_pct"]) / 100
        )
        assert m.identity.porosity + m.identity.relative_density != pytest.approx(1)
        assert float(row["relative_pct"]) == pytest.approx(
            float(row["rho_g_cm3"]) / 2.70 * 100, abs=0.05
        )
        assert float(row["uRelative"]) == pytest.approx(
            float(row["uArch"]) / 2.70 * 100, abs=0.05
        )
        for key, col, err, scale, n in (
            ("rho", "rho_g_cm3", "uArch", 1000, 5),
            ("porosity", "porosity_pct", "uXRM", 0.01, None),
            ("relative_density", "relative_pct", "uRelative", 0.01, 5),
        ):
            cell = m.nominal(key)
            (evidence,) = cell["evidence"]
            assert cell["value"] == pytest.approx(float(row[col]) * scale)
            assert evidence["uncertainty_SI"] == pytest.approx(float(row[err]) * scale)
            assert evidence["n"] == n
            with pytest.raises(osl.NoEstimateError):
                m.estimate(key, 293.15)
    hip = osl.get("Al6061", source="yilmaz-6061", condition="hip")
    assert hip.identity.steps[0].temperature_K == 788.15
    assert dict(hip.identity.parameters)["HIP_pressure_MPa"] == "103"
    t6 = osl.get("6061-T6", source="yilmaz-6061")
    assert t6.id == "table:yilmaz-6061" and len(t6.identity.steps) == 2
    assert not osl.conditions("RAM2", source="yilmaz-6061")


def test_hayward_spectra_and_published_sample_averages():
    cells = rows("hayward-316l")
    assert len(cells) == 12
    for row in cells:
        speed = row["speed_mm_s"]
        transverse = row["table"] == "2"
        m = osl.get(
            "SS316L",
            source="hayward-316l",
            parameters={
                "speed_mm_s": speed,
                "RUS_symmetry": "transverse" if transverse else "isotropic",
            },
        )
        assert not m.check_coverage((293, 300), ["E", "nu"])["supported"]
        assert m.identity.treatment == "unspecified"
        if transverse:
            assert dict(m.identity.parameters)["fit_rms_percent"] == row["rms_pct"]
            for ij in (11, 13, 33, 44, 66):
                val = m.nominal(f"C{ij}_dynamic")
                assert val["value"] == pytest.approx(float(row[f"c{ij}_GPa"]) * 1e9)
                assert val["evidence"][0]["uncertainty_SI"] == pytest.approx(
                    float(row[f"u{ij}"]) * 1e9
                )
            continue
        for key, column, u in (
            ("M", "c11_GPa", "u11"),
            ("G", "c44_GPa", "u44"),
            ("E", "E_GPa", "uE"),
            ("K", "K_GPa", "uK"),
            ("nu", "nu", "unu"),
        ):
            if speed == "1000" and key == "nu":
                with pytest.raises(osl.NoEstimateError):
                    m.nominal("nu_dynamic")
                sample = (
                    row["sample"] if row["sample"] != "average" else "withheld_average"
                )
                v = dict(m.identity.parameters)["Table_3_nu_" + sample].split(" ± ")
                assert list(map(float, v)) == [float(row["nu"]), float(row["unu"])]
                assert "0.2965" in m.identity.details
                continue
            d = m.nominal(key + "_dynamic")
            norm = 1 if key == "nu" else 1e9
            a, b, c = d["evidence"]
            assert a["n"] == 2 and b["specimen_id"] == "S1" and c["specimen_id"] == "S2"
            assert a["basis"] == ("measured" if key in ("M", "G") else "derived")
            e = {"average": a, "S1": b, "S2": c}[row["sample"]]
            assert float(e["original_value"]) == float(row[column])
            assert e["uncertainty_SI"] == pytest.approx(float(row[u]) * norm)
            if row["sample"] == "average":
                assert d["value"] == pytest.approx(float(row[column]) * norm)
                assert np.mean(
                    [float(v["original_value"]) for v in (b, c)]
                ) == pytest.approx(
                    float(row[column]), abs=0.00051 if key == "nu" else 0.0051
                )
        # Invert each pair independently, before rounding and averaging.
        if row["sample"] != "average":
            M, G = float(row["c11_GPa"]), float(row["c44_GPa"])
            K = M - 4 * G / 3
            assert K == pytest.approx(float(row["K_GPa"]), abs=0.012)
            assert 9 * K * G / (3 * K + G) == pytest.approx(
                float(row["E_GPa"]), abs=0.02
            )
            assert (3 * K - 2 * G) / (6 * K + 2 * G) == pytest.approx(
                float(row["nu"]), abs=0.0005
            )


def test_directional_stiffness_and_controls():
    m = osl.get("study:hayward-316l-800-transverse")
    tensor = m.dynamic_stiffness(units="GPa")
    a, b, c, d, e = tensor.components
    assert tensor.axis_3 == "Z" and tensor.temperature_K is None
    assert tensor.source == "hayward-316l" and tensor.condition_id == m.id
    assert tensor.matrix.shape == (6, 6) and tensor.matrix[0, 1] == pytest.approx(93.39)
    assert not tensor.matrix.flags.writeable
    assert tensor.matrix[3, 3] == tensor.matrix[4, 4] == d and tensor.matrix[5, 5] == e
    # Eliminate the two in-plane strains from the uniaxial law.
    ez = c - b * b / (a - e)
    ex = 4 * e * (c * (a - e) - b * b) / (a * c - b * b)
    assert tensor.young([0, 0, 1]) == pytest.approx(ez)
    assert tensor.young([[0, 1, 0], [1, 0, 0], [12, -3, 0]]) == pytest.approx([ex] * 3)
    assert tensor.young([1, 0, 1], units="Pa") == pytest.approx(179.825919394e9)
    assert m.dynamic_stiffness().young([1, 1, 1]) == pytest.approx(
        tensor.young([1, 1, 1]) * 1e9
    )
    assert (
        osl.restore(m.snapshot()).dynamic_stiffness(units="GPa").as_dict()
        == tensor.as_dict()
    )
    with pytest.raises(osl.NoEstimateError):
        m.dynamic_stiffness(293.15)
    with pytest.raises(osl.NoEstimateError):
        osl.get("table:hayward-316l").dynamic_stiffness()
    for v in (
        [],
        [1, 2],
        [0, 0, 0],
        [1, True, 1],
        [0, np.nan, 1],
        [[1, 2, 3], [0, 0, 0]],
    ):
        with pytest.raises(ValueError):
            tensor.young(v)


def test_local_stiffness_rejects_unstable_and_incomplete():
    def build(values):
        return osl.custom(
            "coupon",
            [
                osl.table(key, [270, 310], [x, x], "GPa", method="linear")
                for key, x in zip(
                    (
                        "C11_dynamic",
                        "C13_dynamic",
                        "C33_dynamic",
                        "C44_dynamic",
                        "C66_dynamic",
                    ),
                    values,
                    strict=False,
                )
            ],
            source="local dynamic fit",
            process="LPBF",
            condition="aged",
            build_direction="Z",
        )

    # Isotropic Lamé coefficients of 40 GPa and 20 GPa.
    m = build([80, 40, 80, 20, 20])
    t = m.dynamic_stiffness(280, units="GPa")
    assert t.temperature_K == 280 and t.axis_3 == "Z"
    directions = np.random.default_rng(3).normal(size=(2, 8, 3))
    assert t.young(directions) == pytest.approx(np.full((2, 8), 160 / 3))
    with pytest.raises(osl.NoEstimateError):
        m.dynamic_stiffness()
    with pytest.raises(osl.NoEstimateError):
        build([80, 40, 80, 20]).dynamic_stiffness(280)
    for v in ([80, 80, 80, 20, 20], [80, 40, 80, 20, 80], [80, -80, 80, 20, 20]):
        with pytest.raises(ValueError, match="positive definite"):
            build(v).dynamic_stiffness(280)
    for k, v in (
        ("porosity", 1.2),
        ("porosity", -0.1),
        ("relative_density", 1.01),
        ("relative_density", 0.0),
    ):
        with pytest.raises((ValueError, osl.DataIntegrityError)):
            osl.custom(
                "coupon",
                [osl.table(k, [300], [v])],
                process="LPBF",
                condition="aged",
                source="test",
            )


def test_grcop42_supplier_records_preserve_powder_and_test_scope():
    rows42 = rows("velo3d-42")
    assert len(rows42) == 8
    for row in rows42:
        if row["method"] == "rho":
            m = osl.get("table:velo3d-42")
            assert m.identity.treatment == "unspecified"
            assert m.nominal("rho")["value"] == pytest.approx(
                float(row["value_1"]) * 1000
            )
            continue
        thermal = row["method"] == "k"
        m = osl.get(
            "GRCop-42",
            source="velo3d-42",
            condition="hip",
            parameters={"feedstock": row["powder"]},
            orientation=None if thermal else "vertical",
            **({"form": "test specimen"} if thermal else {}),
        )
        p = dict(m.identity.parameters)
        assert m.identity.steps[0].temperature_K == pytest.approx(
            (1750 - 32) * 5 / 9 + 273.15
        )
        assert p["HIP_pressure_ksi"] == "15"
        assert m.identity.orientation == ("" if thermal else "vertical")
        if thermal:
            assert m.identity.form == "test specimen"
            t = [
                float(Decimal(row[f"T{i}_C"]) + Decimal("273.15")) for i in range(1, 4)
            ]
            assert m.k(
                Q([float(row[f"T{i}_C"]) for i in range(1, 4)], "degC")
            ) == pytest.approx(m.k(t), rel=0, abs=0)
            assert m.k(t) == pytest.approx(
                [float(row[f"value_{i}"]) for i in range(1, 4)]
            )
            assert [m.estimate("k", v).evidence[0].n for v in t] == [int(row["n"])] * 3
            for temp in (min(t) - 1, max(t) + 1, 400, 600):
                with pytest.raises(osl.NoEstimateError):
                    m.k(temp)
        else:
            for i, (key, scale, bound) in enumerate(
                (
                    ("sigma_uts", 1e6, "UTS_MPa"),
                    ("sigma_y_02", 1e6, "Rp02_MPa"),
                    ("elongation", 0.01, "elongation_percent"),
                ),
                1,
            ):
                v = m.nominal(key)
                assert v["value"] == pytest.approx(float(row[f"value_{i}"]) * scale)
                (ev,) = v["evidence"]
                assert ev["n"] == int(row["n"]) and ev["uncertainty_SI"] is None
                lo = row[f"reported_lower_{i}"]
                param = p.get("reported_mean_minus_3sigma_" + bound)
                if lo:
                    assert float(param) == float(lo)
                    assert lo in ev["notes"]
                else:
                    assert param is None
                with pytest.raises(osl.NoEstimateError):
                    m.estimate(key, 298.15)


def test_elementum_t6_surface_and_metric_properties():
    cells = rows("e3d-ram2-t6")
    factors = {
        "sigma_uts": 1e6,
        "sigma_y": 1e6,
        "elongation": 0.01,
        "rockwell_b": 1,
        "E_dynamic": 1e9,
        "k": 1,
        "alpha_model": 1e-6,
    }
    assert len(cells) == 23
    for i, row in enumerate(cells):
        key = row["key"]
        if key.startswith("microinch_"):
            # Each side was rounded independently, to 0.1 micrometre and one microinch.
            for col in ("value", "spread"):
                assert float(row[col]) * 0.0254 == pytest.approx(
                    float(cells[i - 1][col]), abs=0.06271
                )
            continue
        if key.startswith("Ra_"):
            _, face, angle = key.split("_")
            m = osl.get(f"study:e3d-ram2-t6-{face}-{angle}")
            assert m.identity.surface == "as-built " + face + "skin"
            assert dict(m.identity.parameters)["surface_angle_deg"] == angle
            assert dict(m.identity.parameters)["layer_um"] == "40"
            key, scale = "roughness_Ra", 1e-6
        else:
            m = osl.get(
                "table:e3d-ram2-t6" + ("-expansion" if key == "alpha_model" else "")
            )
            scale = factors[key]
        assert m.identity.treatment == "T6" and m.identity.alloy == "A6061-RAM2"
        cell = m.nominal(key)
        assert cell["value"] == pytest.approx(float(row["value"]) * scale)
        (e,) = cell["evidence"]
        if row["spread"]:
            assert e["uncertainty_SI"] == pytest.approx(float(row["spread"]) * scale)
        else:
            assert e["uncertainty_SI"] is None
        if key == "sigma_y":
            assert "13.8 MPa" in e["notes"]
        with pytest.raises(osl.NoEstimateError):
            m.estimate(key, 296.15)
    assert not osl.conditions("Al6061", source="e3d-ram2-t6")
    assert not osl.conditions("RAM2", condition="as-built", source="e3d-ram2-t6")


def test_supra_grade_specific_values_and_units():
    for i, grade in enumerate(("ss316", "ss316l")):
        src = "outokumpu-" + grade
        row = rows(src, "outokumpu-supra")[i]
        m = osl.get("table:" + src)
        assert row["grade"] in m.identity.state
        assert m.identity.alloy.lower() == grade
        assert m.nominal("rho")["value"] == pytest.approx(
            float(row["rho_kg_dm3"]) * 1000
        )
        for key, field, scale in (
            ("k", "k_W_m_K", 1),
            ("cp", "cp_J_kg_K", 1),
            ("E_unspecified", "E_GPa", 1e9),
            ("electrical_resistivity", "r_ohm_mm2_m", 1e-6),
        ):
            assert m.value(key, 293.15) == pytest.approx(float(row[field]) * scale)
        alpha = m.estimate("alpha_mean", 373.15)
        assert alpha.value == pytest.approx(float(row["alpha_20_100_ppm_K"]) * 1e-6)
        assert m.curve("alpha_mean").condition_id == m.id
        assert (
            next(d for d in m.datasets if d.key == "alpha_mean").reference_K == 293.15
        )
        for key, t in (
            ("E", 293.15),
            ("rho", 293.15),
            ("alpha", 373.15),
            ("alpha_mean", 330),
        ):
            with pytest.raises(osl.NoEstimateError):
                m.value(key, t)


@pytest.mark.parametrize(
    "src,key,col",
    (
        ("inco-2978-316", "nu_unspecified", "nu"),
        ("inco-2980-316", "E_unspecified", "E_Mpsi"),
        ("inco-2980-316", "G_unspecified", "G_Mpsi"),
    ),
)
def test_inco_imperial_controls(src, key, col):
    controls = rows(src)
    m = osl.get(
        "study:inco-2980-316-shear" if key == "G_unspecified" else "table:" + src
    )
    t = [float(row["temp_F"]) for row in controls]
    # Independent SI definition of lbf/in².
    unit = 1.0 if col == "nu" else 1e6 * 0.45359237 * 9.80665 / 0.0254**2
    values = [float(row[col]) * unit for row in controls]
    (d,) = m.datasets
    assert d.temperatures == pytest.approx(
        [(x - 32) * 5 / 9 + 273.15 for x in t], abs=2.5e-13
    )
    assert m.value(key, Q(t, "degF")) == pytest.approx(values, rel=1e-13)
    assert m.value(
        key, Q(t, "degF"), units="1" if col == "nu" else "Mpsi"
    ) == pytest.approx([float(row[col]) for row in controls])
    for other in ("E", "nu", "G"):
        with pytest.raises(osl.NoEstimateError):
            m.value(other, Q(300, "degF"))
    assert not osl.conditions("SS316L", source=src)


def test_chen_mixture_estimates_in_separate_alloys():
    for grade in ("42", "84"):
        cells = rows("chen-" + grade, "chen-tables")
        mat = osl.get("table:chen-" + grade)
        assert mat.identity.kind == "calculated"
        assert len(cells) == 8
        assert mat.cp(Q([float(r["temp_C"]) for r in cells], "degC")) == pytest.approx(
            [float(r["cp" + grade + "_J_g_K"]) * 1000 for r in cells]
        )
        assert not osl.conditions(process="LPBF", source="chen-" + grade)


def test_nbs9775_annealed_transport_and_algebraic_check():
    m = osl.get("study:hust70-718-annealed")
    aged = osl.get("obs:lt-in718-age-hardened")
    assert m.identity.steps == (osl.Step("anneal", 1308.15, 3600, "air", "vacuum"),)
    assert m.identity.route == "unspecified"
    assert m.k(20) == 2.93 and aged.k(20) == 2.40
    root = Path(__file__).resolve().parents[1] / "fixtures"
    for d in m.datasets:
        name = "nbs9775-specimen.csv" if d.key == "rho" else "nbs9775-table7.csv"
        assert (
            d.source_sha256
            == sha256((root / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        )
        assert "Normalized numerical cells" in d.source_hash_basis
    with (root / "nbs9775-specimen.csv").open(encoding="utf-8") as stream:
        (row,) = csv.DictReader(stream)
    assert m.rho(Q(float(row["T_degC"]), "degC")) == pytest.approx(8260.8)
    assert row["hardness_as_reported"] == "B85" and m.identity.nominal_properties == ()
    with (root / "nbs9775-table7.csv").open(encoding="utf-8") as stream:
        _, *table = csv.reader(stream)
    assert len(table) == 40
    mismatch = []
    for s, ks, rs, ls in table:
        t, k, r, L = map(float, (s, ks, rs, ls))
        a = m.estimate("k", t)
        b = m.estimate("electrical_resistivity", t)
        assert a.value == k and b.value == pytest.approx(r * 1e-9, rel=1e-13, abs=0)
        assert a.evidence[0].basis == "published_fit"
        if 50 <= t <= 200:
            assert a.evidence[0].uncertainty_SI == pytest.approx(k * 0.007)
        else:
            assert a.evidence[0].uncertainty_SI is None
        assert b.evidence[0].uncertainty_SI == pytest.approx(
            r * 1e-9 * 0.0025, rel=1e-13, abs=0
        )
        # L = k r / T. Include all printed rounding intervals. Some L
        # entries above 10 end in a zero unsupported by the k and r columns.
        delta = 0.0005 if t == 6 else 0.005
        lo = (k - delta) * (r - 0.5) / (10 * t)
        hi = (k + delta) * (r + 0.5) / (10 * t)
        if hi < L - 0.005 or lo > L + 0.005:
            mismatch.append(t)
        assert hi >= L - 0.05 and lo <= L + 0.05
    assert mismatch == [9, 16, 20, 30, 40, 55, 65, 70]
    assert "lorenz_number" not in m.identity.properties
    assert m.k(77) == pytest.approx(6.416)
    for t in (4, 5.999, 280.001, 293.15):
        with pytest.raises(osl.NoEstimateError):
            m.k(t)
    with pytest.raises(osl.NoEstimateError):
        m.rho(280)


@pytest.mark.filterwarnings("ignore::opensolids.EstimateWarning")
def test_nasa_handbook_mechanical_and_resistivity_limits():
    m = osl.get("table:snp-718")
    shear = m.curve("G_unspecified", units="GPa")
    assert shear(500) == pytest.approx(74.02, abs=0.005)
    assert not set(m.identity.properties) & {"G", "G_dynamic"}
    assert m.value("electrical_resistivity", 1500) == pytest.approx(1.336675e-6)
    with pytest.raises(osl.NoEstimateError):
        m.value("electrical_resistivity", 1548)
    assert m.identity.transitions[0].minimum_K == 1533
    assert not m.check_coverage((100, 900))["analyses"]["linear_elastic"]["supported"]
    cu = osl.get("table:snp-84")
    prop = cu.curve("electrical_resistivity", units="microohm*cm")
    assert prop(150) == pytest.approx(1.2296875)
    assert prop(np.nextafter(150.0, 151.0)) == pytest.approx(1.2138)
    for span in [(20, 150), (151, 500)]:
        assert cu.check_coverage(span, ["electrical_resistivity"])["continuous"]
    assert not cu.check_coverage((150, 151), ["electrical_resistivity"])["continuous"]
    with pytest.raises(osl.NoEstimateError):
        prop.integral(140, 160)


@pytest.mark.filterwarnings("ignore::opensolids.EstimateWarning")
def test_nasa_handbook_conductivity_branches_and_terminal_point():
    m = osl.get("table:snp-718")
    k = m.curve("k")
    assert k([5, 25, 50, 100, 150, 1350, 1367]) == pytest.approx(
        [0.38, 2.96, 5.04, 7.10, 8.32, 28.31, 28.59], abs=0.005
    )
    assert m.estimate("k", 1367).method == "point"
    for t in [4, 101, 115, 149, 1351, 1366, 1368]:
        with pytest.raises(osl.NoEstimateError):
            k(t)
    for a, b in [(80, 160), (1367, 1200)]:
        with pytest.raises(osl.NoEstimateError):
            k.integral(a, b)
    with pytest.raises(osl.NoEstimateError):
        k.derivative(1367)
    r = m.check_coverage((80, 1367), ["k"])
    assert r["common"]["intervals_K"] == [[80, 100], [150, 1350]]
    assert r["common"]["points_K"] == [1367]
    assert len(r["common"]["internal_gaps_K"]) == 2
    assert r["common"]["model_inputs"] == ["k"]
    assert r["common"]["endpoints_supported"] and not r["supported"]
    s = m.check_coverage((80, 100), ["k", "cp", "rho"])
    assert s["analyses"]["transient_thermal"]["supported"]
    assert s["common"]["model_inputs"] == ["k", "cp", "rho"]


@pytest.mark.parametrize(
    "state,uts,hardness,elongation",
    [
        (
            "F",
            (223, 189, 179, 163, 169),
            (74, 72, 70.6, 70.4, 68.6),
            (4.1, 3.9, 3.1, 2.7, 2.5),
        ),
        (
            "T6",
            (286, 286, 287, 291, 270),
            (106, 102, 106.4, 108.4, 108.4),
            (8.2, 6, 4.1, 3.3, 2.3),
        ),
    ],
)
def test_sand_cast_plate_sections_are_separate(state, uts, hardness, elongation):
    for i, t in enumerate(("2.0", "2.5", "3.0", "3.5", "4.0")):
        m = osl.get(
            "AlSi10Mg",
            process="casting",
            source="neuser22",
            temper=state,
            parameters={"section_mm": t},
        )
        assert m.identity.reported_designation == "EN AC-43000"
        assert m.nominal("sigma_uts", units="MPa")["value"] == pytest.approx(uts[i])
        assert m.nominal("brinell_hardness")["value"] == pytest.approx(hardness[i])
        assert m.nominal("elongation", units="%")["value"] == pytest.approx(
            elongation[i]
        )
        assert not m.at(298.15)
        if state == "T6":
            assert m.identity.steps[0].cooling == "water quench"
            assert m.identity.steps[1].duration_s == 21600
        else:
            assert not m.identity.steps and m.identity.treatment == "as_cast"
            assert "unspecified" in m.statistics("sigma_uts", None)["uncertainty_kind"]
    assert not osl.conditions(
        "AlSi10Mg", source="neuser22", parameters={"section_mm": "2.25"}
    )


def test_twin_roll_uses_own_treatments_and_trc_comparison_column():
    profiles = osl.conditions("AlSi10Mg", variant="twin-roll casting")
    assert len(profiles) == 3
    for state, ys, uts, ef, hb in (
        ("as-cast", 127, 259, 7.6, 73.2),
        ("ht1", 117, 244, 20.2, 70.4),
        ("ht2", 241, 319, 12.1, 107.3),
    ):
        m = osl.get("study:neuser23-alsi-trc-" + state)
        assert m.identity in profiles
        assert m.nominal("brinell_hardness")["value"] == pytest.approx(hb)
        y = m.nominal("sigma_y", units="MPa")
        assert y["value"] == pytest.approx(ys)
        assert y["evidence"][0]["reading_allowance"] == "±1 MPa"
        assert "sigma_y_02" not in m.identity.nominal_properties
        strength = m.nominal("sigma_uts", units="MPa")
        assert strength["value"] == pytest.approx(uts)
        assert ("Table 5" in strength["locator"]) == (state != "ht1")
        assert m.nominal("elongation", units="%")["value"] == pytest.approx(ef)
    heat = osl.get("AlSi10Mg", variant="twin-roll casting", temper="T6")
    assert heat.identity.steps[-1].duration_s == 16200
    assert heat.identity.steps[0].cooling == ""


def test_lpbf_exposure_is_a_comparison_and_never_a_tensile_estimate():
    reference = rows("diegidio23-oa")
    assert len(reference) == 2
    for row in reference:
        c = row["condition"]
        key = c.lower()
        hot = osl.get("AlSi10Mg", condition=c, source="diegidio22-hot")
        oa = osl.get("study:diegidio23-oa-alsi-" + key)
        room = osl.get("AlSi10Mg", condition=c, source="diegidio23-tension")
        assert room.id != hot.id != oa.id
        assert row["comparison"] == c + "-RT"
        assert (
            room.identity.orientation == "vertical" and hot.identity.orientation == ""
        )
        assert not room.at(298.15) and not hot.at(298.15)
        assert hot.identity.steps[-1].duration_s == 1800
        assert oa.identity.steps[:-2] == hot.identity.steps[:-1]
        prior = oa.identity.steps[-2]
        assert (
            prior.temperature_K
            == Q(float(row["prior_exposure_C"]), "degC").to("K").magnitude
        )
        assert prior.duration_s == 3600 * int(row["exposure_h"])
        temp = Q(int(row["test_C"]), "degC")
        assert set(oa.at(temp)) == {"sigma_y_loss", "sigma_uts_loss"}
        for prop in ("sigma_y", "sigma_uts"):
            expected = float(row[prop + "_loss_pct"])
            assert oa.estimate(prop + "_loss", temp, units="%").value == pytest.approx(
                expected
            )
            assert oa.estimate(prop + "_loss", temp).value == pytest.approx(
                expected / 100
            )
            with pytest.raises(osl.NoEstimateError):
                oa.estimate(prop, temp)
        assert not oa.at(483.15)
        assert not oa.check_coverage((473.15, 473.15), ["sigma_y"])["supported"]
        assert not hot.check_coverage((473.15, 473.15), ["hardening"])["supported"]
        assert hot.estimate("hollomon_n", temp).value == pytest.approx(
            0.05 if c == "T5" else 0.02
        )
        assert hot.estimate("sigma_y", temp, units="MPa").value == pytest.approx(
            144 if c == "T5" else 129
        )
        assert hot.estimate("sigma_uts", temp, units="MPa").value == pytest.approx(
            160 if c == "T5" else 133
        )
        assert room.nominal("sigma_y", units="MPa")["value"] == pytest.approx(
            256 if c == "T5" else 251
        )
        with pytest.raises(osl.NoEstimateError):
            hot.estimate("sigma_y_02", temp)
        with pytest.raises(osl.NoEstimateError):
            hot.estimate("sigma_y", 473.16)
    assert not osl.conditions("AlSi10Mg", condition="T5", source="diegidio23-oa")


@pytest.mark.parametrize(
    "tag,fs,sd,hb,coated_fs,hv",
    [
        ("t5", 92, 15e6, 110, 142, 122),
        ("t6r", 108, None, 72, 134, 85),
    ],
)
def test_fixed_cycle_strength_scatter_runout_and_coating_are_scoped(
    tag, fs, sd, hb, coated_fs, hv
):
    key = "fatigue_strength_2e6_50"
    m = osl.get("study:diegidio23-hcf-alsi-" + tag)
    s = m.statistics(key, 298.15)
    assert (s["value"], s["uncertainty"], s["n"]) == (fs * 1e6, sd, 15)
    assert dict(m.identity.parameters)["runout_cycles"] == "2000000"
    assert not m.fatigue_tests() and not m.at(473.15)
    assert not m.check_coverage((298.15, 298.15), [key])["analyses"]["fatigue"][
        "supported"
    ]
    runout = osl.get(m.id + "-runout")
    assert runout.nominal("brinell_hardness")["value"] == hb
    assert not runout.at(473.15)
    base = "study:diegidio23-dlc-alsi-" + tag + "-c-"
    tensile, fatigue, hardness = (
        osl.get(base + kind) for kind in ("tension", "fatigue", "hardness")
    )
    assert not tensile.identity.temper and "DLC" in tensile.identity.surface
    assert not osl.conditions(tensile.id, condition=tag)
    assert key not in tensile.identity.nominal_properties
    assert fatigue.nominal(key, units="MPa")["value"] == pytest.approx(coated_fs)
    assert not fatigue.at(298.15)
    assert hardness.nominal("vickers_hardness", units="kgf/mm^2")[
        "value"
    ] == pytest.approx(hv)
    assert "vickers_hardness" not in tensile.identity.nominal_properties
