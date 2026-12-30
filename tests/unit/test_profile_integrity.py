"""Guard the boundaries between conditions, source coordinates and measurement methods."""

from dataclasses import replace
from types import SimpleNamespace

import pytest

import opensolids as osl
from opensolids import _explorer, observations
from opensolids import _profiles as library
from opensolids._profiles import _nickel, _revisions
from opensolids._profiles import _series as data


@pytest.fixture
def measured():
    return data.reference("cucrzr-lpbf-dat-zheng", "k", room=True)


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        ({"room": "no"}, "boolean"),
        ({"breakpoints_K": (298.15,)}, "Invalid profile branch"),
        ({"temperatures": (310.0,)}, "ambient basis"),
        ({"values": (0.1, 0.2)}, "coordinates do not align"),
        ({"original_temperatures": ([25, "degC"],)}, "native temperature"),
        ({"original_temperatures": ((24, "degC"),)}, "Kelvin coordinate"),
        ({"row_ids": ((),)}, "Missing or duplicate"),
        ({"row_ids": (["1" * 24],)}, "immutable"),
    ],
)
def test_tables_reject_malformed_support_and_missing_rows(measured, changes, error):
    with pytest.raises(osl.DataIntegrityError, match=error):
        replace(measured, **changes)


def test_equation_breakpoints_are_finite_interior_and_increasing():
    curve = data.reference("al-6061-t6", "eps_th")
    lo, hi = curve.temperatures
    for points in ((lo,), (hi,), (float("nan"),), (20, 18), (18, 18)):
        with pytest.raises(osl.DataIntegrityError, match="Invalid profile branch"):
            replace(curve, breakpoints_K=points)


def test_expansion_requires_a_real_reference_and_a_forward_interval(measured):
    make = data.table
    for ref in (None, 0, True, float("nan")):
        with pytest.raises(osl.DataIntegrityError, match="Missing expansion"):
            make(measured.source, "eps_th", "1", (373.15,), (0.002,), reference_K=ref)
    for ref in (373.15, 400):
        with pytest.raises(osl.DataIntegrityError, match="Invalid mean expansion"):
            make(
                measured.source,
                "alpha_mean",
                "ppm/K",
                (373.15,),
                (21,),
                reference_K=ref,
            )


def test_models_must_have_physical_values_between_endpoints(measured):
    def equation(**kwargs):
        return data.Series(
            measured.source, "rho", "kg/m^3", (1.0, 3.0), (), "model", **kwargs
        )

    # At both endpoints the density is positive, but at 2 K it is negative.
    with pytest.raises(osl.DataIntegrityError, match="Nonphysical"):
        equation(coefficients=(3.5, -4.0, 1.0))
    with pytest.raises(osl.DataIntegrityError, match="Unexpected profile polynomial"):
        equation(coefficients=(1.0, True))
    with pytest.raises(osl.DataIntegrityError, match="Unexpected profile polynomial"):
        equation(coefficients=(1.0, 0.1), room=True)
    with pytest.raises(osl.DataIntegrityError, match="Unexpected profile equation"):
        data.reference("al-6061-t6", "k", room=True)
    with pytest.raises(osl.DataIntegrityError, match="revision changed"):
        replace(data.reference("al-6061-t6", "k"), revision="0" * 64).guard()


def test_reference_knots_require_matching_evaluated_temperatures(monkeypatch):
    mid = "cucrzr-lpbf-dat-zheng"
    m = osl.material(mid)
    result = SimpleNamespace(row_ids=("1" * 24,), evaluated_temperature_K=(300.0,))
    stub = SimpleNamespace(
        curve=m.curve,
        metadata=m.metadata,
        condition=m.condition,
        name=m.name,
        evaluate=lambda *args, **kwargs: result,
    )
    monkeypatch.setattr(data, "material", lambda *args, **kwargs: stub)
    with pytest.raises(osl.DataIntegrityError, match="Unaligned source knots"):
        data.reference(mid, "k")


def test_group_means_reject_incompatible_or_repeated_evidence(measured):
    with pytest.raises(osl.DataIntegrityError, match="Empty profile panel"):
        data._mean([], "label", "note")
    with pytest.raises(osl.DataIntegrityError, match="overlapping"):
        data._mean([measured, measured], "label", "note")
    (borrowed,) = data.proxy("Other treatment", measured)
    for reason, item in [("", measured), ("Another treatment", borrowed)]:
        with pytest.raises(osl.DataIntegrityError, match="explicit reason"):
            data.proxy(reason, item)
    for other in (
        replace(measured, room=False),
        replace(measured, original_temperatures=((25, "degC"),)),
        replace(measured, input_basis=("calculated",)),
        borrowed,
    ):
        with pytest.raises(osl.DataIntegrityError, match="Incompatible"):
            data._mean([measured, other], "label", "note")


def test_observations_do_not_swap_static_and_dynamic_or_imply_room():
    with pytest.raises(osl.DataIntegrityError, match="dynamic modulus"):
        data.observed(
            observations.pilot, ("el-bam-in-a-v-1",), "E", (1073.15,), "bar", "note"
        )
    with pytest.raises(osl.DataIntegrityError, match="dynamic modulus"):
        data.observed(
            observations.experimental,
            ("lc-lehmhus-0",),
            "E_dynamic",
            (),
            "bar",
            "note",
            rt=True,
            room=True,
        )
    with pytest.raises(osl.DataIntegrityError, match="ambient profile"):
        data.observed(
            observations.thermal,
            ("lc-akwaboa-7",),
            "rho",
            (),
            "coupon",
            "note",
            rt=True,
        )


def test_observation_series_require_matching_methods_and_coordinates(monkeypatch):
    cid = "el-bam-in-a-v-1"

    def get(t):
        return observations.pilot().get(condition_id=cid, property="E", temperature=t)

    first, last = get(973.15), get(1073.15)
    for second, error in (
        (replace(last, method="uniaxial_tensile"), "Mixed profile"),
        (replace(last, revision="0" * 64), "Mixed profile"),
        (first, "Unaligned observation"),
    ):
        group = {973.15: first, 1073.15: second}
        catalog = SimpleNamespace(get=lambda rows=group, **q: rows[q["temperature"]])
        monkeypatch.setattr(data, "_pack", lambda loader, current=catalog: current)
        with pytest.raises(osl.DataIntegrityError, match=error):
            data.observed(
                observations.pilot, (cid,), "E_dynamic", tuple(group), "bar", "note"
            )


def test_tensile_means_require_expected_specimens(monkeypatch):
    condition = "aa-adams-ram-xy"

    def mean(n):
        return data.tensile_mean(
            observations.cryogenic,
            condition,
            20,
            count=n,
            label="XY",
            locator="Table 4",
            note="Point test",
        )

    with pytest.raises(osl.DataIntegrityError, match="Unexpected tensile group size"):
        mean(3)
    rows = observations.cryogenic().find(
        condition_id=condition, property="E", temperature=20
    )
    duplicate = SimpleNamespace(find=lambda **q: [rows[0]] * len(rows))
    monkeypatch.setattr(data, "_pack", lambda loader: duplicate)
    with pytest.raises(osl.DataIntegrityError, match="Invalid tensile panel"):
        mean(5)


def test_316_never_switches_bar_if_the_selected_heat_is_incomplete(monkeypatch):
    monkeypatch.setattr(
        observations, "steel", lambda: SimpleNamespace(find=lambda **q: [])
    )
    with pytest.raises(osl.DataIntegrityError, match="Type 316 bar"):
        _nickel._matolich()


def test_inventory_rejects_ambiguous_names_wrong_process_and_missing_pins(
    measured, monkeypatch
):
    entry = library._NAMES["CuCrZr"]
    with pytest.raises(osl.DataIntegrityError, match="Empty profile"):
        library._build(replace(entry, recipe=lambda: ()))
    with pytest.raises(osl.DataIntegrityError, match="Printed input"):
        library._build(replace(entry, recipe=lambda: (measured,)))
    entries = library.ENTRIES
    monkeypatch.setattr(library, "ENTRIES", (*entries, entry))
    with pytest.raises(osl.DataIntegrityError, match="Duplicate profile name"):
        library._index()
    monkeypatch.setattr(
        library,
        "ENTRIES",
        tuple(replace(e, aliases=("SS316",)) if e == entry else e for e in entries),
    )
    with pytest.raises(osl.DataIntegrityError, match="Ambiguous profile alias"):
        library._index()
    monkeypatch.setattr(library, "ENTRIES", entries)
    monkeypatch.delitem(_revisions.REVISIONS, "6061 AM")
    with pytest.raises(osl.DataIntegrityError, match="inventory changed"):
        osl.verify_installation()


def test_explorer_uses_checkout_only_with_source_layout(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    pkg = root / "src" / "opensolids"
    pkg.mkdir(parents=True)
    monkeypatch.setattr(_explorer, "__file__", str(pkg / "_explorer.py"))
    assert _explorer._location() == pkg / "explorer.html"
    (root / "pyproject.toml").touch()
    assert _explorer._location() == root / "materials" / "explorer.html"
    (pkg / "explorer.html").touch()
    assert _explorer._location() == pkg / "explorer.html"
