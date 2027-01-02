"""Promote only reviewed single-condition inputs. Preserve every other row for discovery."""

from __future__ import annotations

import json
import math
from collections import defaultdict

from .._immutable import thaw
from .._profiles._series import Series, Source
from ..units import UREG, as_array_with_scalar_flag
from ..validation import DataIntegrityError
from ._dataset import Evidence, bind
from ._identity import Condition, alloy_name, attributes, family

# These are the only allowed cross-specimen joins in this registry. Different
# build labels and different temperatures alone can never create a join.
JOINS = {
    **{
        f"lt-cucrzr-lpbf-{op}": (f"lt-cucrzr-lpbf-{op}", f"lt-cucrzr-lpbf-{op}-k")
        for op in ("ab", "da", "sa", "saa")
    },
    "in718-lpbf-aged-weiss": (
        "lt-in718-slm-x-transport",
        "lt-in718-slm-x-strain",
        "lt-in718-slm-heat",
    ),
}
_JOIN_REASON = {
    "lt-kim": "Kim Tables 4–5 identify the same LPBF feedstock and heat-treatment group. Conductivity uses a block, strength uses pin-loaded bars. Coupon-level density and orientation are unresolved. No inference between treatments.",
    "lt-weiss": "Weiss §§2–3 identify the same heat-treated SLM cube. Transport and strain are in x. Heat capacity is the separate calorimetry specimen. No transfer from z.",
}

# Only these series have reviewed interpolation within each individual grid.
# In particular, reported strengths and isolated test results stay points.
_LINEAR = {
    "lt-kim": {"k"},
    "lt-umezawa": {"k"},
    "lt-hust": {"k", "electrical_resistivity", "lorenz_number"},
    "lt-weiss": {"k", "cp", "eps_th", "electrical_conductivity"},
    "lt-weston": {"M_dynamic", "E_dynamic", "nu_dynamic", "G_dynamic", "K_dynamic"},
    "lc-akwaboa": {"k", "cp", "diffusivity"},
    "lc-xie": {"cp", "diffusivity"},
    "sx-chen": {"alpha_mean", "eps_th"},
    "tm-chen": {"diffusivity"},
    "ss-nasa65": {"k"},
    "ss-bam": {"E_dynamic", "G_dynamic"},
    "el-bam-in718": {"E_dynamic", "G_dynamic"},
}
_POINT = {
    "ni-nist-2681",
    "song26",
    "degroh07",
    "as-di",
    "lc-xie",
    "lt-ahmad",
    "lt-niu",
    "lt-han",
    "lt-kim",
    "lt-ono",
    "lt-ono-2006",
    "lt-umezawa",
    "aa-shenton",
    "ss-bam",
}
_FIELDS = {
    "emissivity_ir",
    "tmf_cycles",
    "compressive_yield",
    "M_dynamic",
    "k",
    "cp",
    "rho",
    "diffusivity",
    "eps_th",
    "alpha_mean",
    "E",
    "sigma_y",
    "sigma_uts",
    "nu",
    "elongation",
    "reduction_of_area",
    "electrical_conductivity",
    "electrical_resistivity",
    "lorenz_number",
    "E_dynamic",
    "nu_dynamic",
    "K_dynamic",
    "G_dynamic",
}


def visible_key(r):
    if r.method in ("dynamic_flexural", "dynamic_torsional", "dynamic_ultrasonic"):
        return {
            "longitudinal_modulus": "M_dynamic",
            "E": "E_dynamic",
            "nu": "nu_dynamic",
            "shear_modulus": "G_dynamic",
            "bulk_modulus": "K_dynamic",
        }.get(r.property, r.property)
    return {"reduction_area": "reduction_of_area"}.get(r.property, r.property)


def _evidence(r):
    o = r.original
    allowance = r.history.get("reading_allowance")
    if not allowance:
        allowance = (
            {
                k: v
                for k, v in (r.history.get("figure") or {}).items()
                if "allowance" in k
            }
            if hasattr(r.history.get("figure"), "items")
            else {}
        )
    return Evidence(
        r.row_id,
        r.basis,
        r.locator,
        r.statistic,
        r.n,
        r.uncertainty_SI,
        r.uncertainty_kind or "",
        r.notes or "",
        r.specimen_id or "",
        str(o.get("value", "")),
        o.get("unit", ""),
        str(o.get("temperature", "")),
        o.get("temperature_unit", ""),
        (
            "0.2% offset compressive yield"
            if r.property == "compressive_yield"
            else "0.2% offset"
            if r.property == "sigma_y" and r.history.get("offset_pct") == 0.2
            else "0.2% proof strength"
            if r.property == "sigma_y" and r.source_id in ("ht-avila", "ns-718-sonntag")
            else str(r.history.get("yield_definition", "") or "")
        ),
        json.dumps(thaw(allowance), sort_keys=True, ensure_ascii=False)
        if allowance
        else "",
    )


def _bind(s, owner, rows):
    src = rows[0].source
    by_id = {r.row_id: r for r in rows}
    evidence = tuple(
        tuple(_evidence(by_id[uid]) for uid in group) for group in s.row_ids
    )
    if any(
        r.held
        or r.source_id != s.source.identifier
        or r.revision != s.revision
        or visible_key(r) != s.key
        for group in s.row_ids
        for uid in group
        for r in (by_id[uid],)
    ):
        raise DataIntegrityError(f"Incompatible observation inputs for {owner}")
    return bind(
        s,
        owner,
        src.rights,
        rights_url=src.rights_url,
        doi=src.doi,
        citation=src.title,
        source_sha256=src.sha256,
        source_hash_basis=src.attribution.get("sha256_basis")
        or "Observation catalog source artifact",
        evidence=evidence,
    )


_NOMINAL = frozenset(
    (
        "kringe23",
        "lc-candela",
        "ni-718-surface",
        "gc-mahtabi",
        "aa-hosseini",
        "cp-pacheco",
        "lc-lehmhus",
        "tm-chierici",
        "lc-zheng",
        "tm-tosto",
        "lc-akwaboa",
        "tm-promakhov",
        "lc-biffi",
        "sup-osipovich",
        "sup-wright",
    )
)


def _nominal(owner, key, group):
    # One reported result only. A multi-specimen panel is still available via
    # observations(), without an automatic mean or an arbitrary first result.
    if len(group) != 1 or key not in _FIELDS:
        return None
    r = group[0]
    if r.source_id not in _NOMINAL or r.held or r.T_K is not None or r.value_SI is None:
        return None
    source = Source(
        r.source_id,
        r.condition.material,
        r.condition.route,
        r.condition.state,
        r.source.url,
        r.locator or r.source.title,
        r.condition.details or r.source.title,
        r.method,
    )
    item = Series(
        source,
        key,
        r.unit,
        (),
        (r.value,),
        "reported_nominal",
        room=True,
        row_ids=((r.row_id,),),
        revision=r.revision,
        input_basis=(r.basis,),
    )
    return _bind(item, owner, group)


def _replicate_series(owner, key, group):
    """Reviewed direct averages within a single test condition and setpoint.

    Keep each original row addressable. The panels are not independent batches.
    Missing/held tests are never replaced or carried between temperatures.
    """
    r = group[0]
    if key not in {"sigma_uts", "sigma_y", "E", "elongation", "reduction_of_area"}:
        return None
    expected = {
        "allen12": (4,) * 11,
        "ns-718-sonntag": (2, 2),
        "aa-adams": (5,),
        "lt-tobler": (2, 2, 3),
    }
    if r.source_id == "ht-avila":
        expected["ht-avila"] = (
            2
            if r.condition_id == "ht-hr-tension"
            and key in ("elongation", "reduction_of_area")
            else 3,
            1,
        )
    if r.source_id == "cv-aerojet":
        if r.condition_id == "cv-plate" and key == "sigma_y":
            return None
        expected["cv-aerojet"] = (
            (2,)
            if r.condition_id == "cv-plate"
            else (4,) * (4 if key == "sigma_y" else 5)
        )
    if r.source_id not in expected:
        return None
    samples = defaultdict(list)
    for x in group:
        if x.T_K is not None and not x.held and x.value_SI is not None:
            samples[x.T_K].append(x)
    panels = [
        sorted(rows, key=lambda o: o.row_id) for _, rows in sorted(samples.items())
    ]
    if tuple(map(len, panels)) != expected[r.source_id] or any(
        len({x.specimen_id or x.locator for x in panel}) != len(panel)
        for panel in panels
    ):
        raise DataIntegrityError(f"Unreviewed specimen group {owner}/{key}")
    if any(x.held and x.T_K in samples for x in group):
        raise DataIntegrityError("Partial hold in a specimen panel")
    if (
        len(
            {(x.condition_id, x.method, x.revision, x.unit, x.source_id) for x in group}
        )
        != 1
    ):
        raise DataIntegrityError("Mixed specimen protocol")
    native = tuple(
        (float(panel[0].original["temperature"]), panel[0].original["temperature_unit"])
        for panel in panels
    )
    temperatures = tuple(
        as_array_with_scalar_flag(UREG.Quantity(t, unit))[0].item()
        for t, unit in native
    )
    values = tuple(math.fsum(x.value for x in panel) / len(panel) for panel in panels)
    source = Source(
        r.source_id,
        r.condition.material,
        r.condition.route,
        r.condition.state,
        r.source.url,
        r.source.title,
        "OpenSolids arithmetic mean at each setpoint, or one test where n=1. Only reported, released individual specimens. See records() for the inputs. "
        + r.condition.details,
        r.method,
    )
    s = Series(
        source,
        key,
        r.unit,
        temperatures,
        values,
        "replicate_points",
        row_ids=tuple(tuple(x.row_id for x in panel) for panel in panels),
        revision=r.revision,
        input_basis=tuple("measured" if len(p) == 1 else "derived" for p in panels),
        original_temperatures=native,
    )
    return _bind(s, owner, group)


def _series(owner, key, group, old):
    valid = [
        r for r in group if not r.held and r.value_SI is not None and r.T_K is not None
    ]
    first = group[0]
    # A pre-reviewed series can have a fixed replicate definition. Require all
    # contributors to be in this one condition and in the released unheld set.
    old_y = old.get((first.condition_id, key))
    if old_y:
        if any(
            r.held
            and r.T_K is not None
            and old_y.temperatures
            and old_y.temperatures[0] <= r.T_K <= old_y.temperatures[-1]
            for r in group
        ):
            raise DataIntegrityError(f"Unresolved interior hold in {owner} / {key}")
        return _bind(old_y, owner, group)
    panel = _replicate_series(owner, key, group)
    if panel:
        return panel
    if key not in _FIELDS or not valid:
        return _nominal(owner, key, group)
    if first.source_id == "song26":
        # The printed chart has two repeated abscissas. Never infer a
        # specimen assignment or average results at a rounded coordinate.
        from collections import Counter

        repeats = Counter(r.T_K for r in valid)
        expected = {"beam1": {558.15: 2}, "beam2": {429.15: 2}, "plate": {}}
        if {t: n for t, n in repeats.items() if n > 1} != expected[
            first.condition_id.split("-")[-1]
        ]:
            raise DataIntegrityError("Unreviewed IR repeat group")
        valid = [r for r in valid if repeats[r.T_K] == 1]
    first = valid[0]
    valid.sort(key=lambda r: r.T_K)
    linear = key in _LINEAR.get(first.source_id, ())
    if not linear and first.source_id not in _POINT:
        return None
    if (
        len({r.T_K for r in valid}) != len(valid)
        or len(
            {
                (
                    r.source_id,
                    r.condition_id,
                    r.method,
                    r.revision,
                    r.reference_K,
                    r.unit,
                )
                for r in valid
            }
        )
        != 1
    ):
        return None
    # Missing or rejected knots on any part of the test grid preclude a
    # continuous interpretation. Only individual unheld coordinates remain.
    linear = linear and not any(r.held or r.value_SI is None for r in group)
    if first.source_id == "lc-akwaboa" and len(valid) != 4:
        linear = False
    temps = tuple(r.T_K for r in valid)
    native = ()
    use_si = first.unit in ("% IACS", "1e-8 V^2/K^2")
    unit = first.unit_SI if use_si else first.unit
    if first.source_id in ("song26", "degroh07"):
        native = tuple((int(float(r.original["temperature"])), "degC") for r in valid)
        temps = tuple(
            as_array_with_scalar_flag(UREG.Quantity([t for t, _ in native], "degC"))[
                0
            ].tolist()
        )
    if first.source_id == "ss-nasa65":
        native = tuple((int(r.original["temperature"]), "degF") for r in valid)
        temps = tuple(
            as_array_with_scalar_flag(UREG.Quantity([t for t, _ in native], "degF"))[
                0
            ].tolist()
        )
        unit = "Btu_it/(hr*ft*delta_degF)"
    source = Source(
        first.source_id,
        first.condition.material,
        first.condition.route,
        first.condition.state,
        first.source.url,
        first.locator or first.source.title,
        first.condition.details or first.source.title,
        first.method or "",
    )
    s = Series(
        source,
        key,
        unit,
        temps,
        tuple(r.value_SI if use_si else r.value for r in valid),
        "observation" if linear else "observation_points",
        reference_K=first.reference_K,
        row_ids=tuple((r.row_id,) for r in valid),
        revision=first.revision,
        input_basis=tuple(r.basis for r in valid),
        original_temperatures=native,
    )
    return _bind(s, owner, valid)


def _parameters(rows):
    names = {
        "power_W",
        "hatch_um",
        "layer_um",
        "speed_m_per_s",
        "machine",
        "atmosphere",
        "scan",
        "recoater",
        "build_axis",
        "build_orientation",
        "energy_density_J_mm3",
        "surface",
        "heat",
        "vendor",
        "block_label",
        "designation",
        "prior_treatment",
        "camera",
        "band_um",
        "window_transmission",
        "window",
        "heating",
        "wall_mm",
        "channels",
        "surface_target_K",
        "grain_orientation",
    }
    values = defaultdict(set)
    for row in rows:
        for name, value in row.history.items():
            if name in names and value not in (None, ""):
                values[name].add(str(value))
    return tuple(sorted((k, next(iter(v))) for k, v in values.items() if len(v) == 1))


def _info(group_id, ids, rows, cs):
    c = cs[0]
    alloy = alloy_name(c.material)
    source_ids = tuple(sorted({r.source_id for r in rows}))
    if len(source_ids) != 1 or len({(a.material, a.state, a.route) for a in cs}) != 1:
        raise DataIntegrityError(f"Unreviewed condition join for {group_id}")
    source = source_ids[0]
    params = _parameters(rows)
    treatment, temper, steps = attributes(c.condition_id, alloy, c.state)
    why = (
        _JOIN_REASON[source]
        if len(cs) > 1
        else "One source condition. No transfer to a different specimen group or process."
    )
    orientation = c.orientation
    surface = ""
    if group_id.startswith("lc-lehmhus-"):
        surface = "turned" if group_id.endswith("0t") else "as-built"
    elif group_id.startswith("tm-316l-") and c.route == "LPBF":
        surface = "sandblasted"
    elif group_id.startswith("ni-718-ab-"):
        surface = "as-built"
    elif group_id.startswith("dur-al-"):
        surface = "hand polished through P4000"
    elif group_id.startswith("ni-718-pm-"):
        surface = "post-machined"
    elif group_id.startswith("ni-718-hybrid-"):
        surface = "in-envelope micro-milled"
    if group_id == "in718-lpbf-aged-weiss":
        orientation = "x"
    # Numerical fields which vary among specimens stay with the original rows.
    composition = ""
    reported = " | ".join(
        dict.fromkeys(x.reported_material for x in cs if x.reported_material)
    )
    if source == "degroh07":
        (composition,) = {
            r.history["composition_table_1"]
            for r in rows
            if "composition_table_1" in r.history
        }
    chemistry = {
        json.dumps(thaw(r.chemistry), sort_keys=True, ensure_ascii=False)
        for r in rows
        if r.chemistry
    }
    if len(chemistry) == 1:
        composition = next(iter(chemistry))
    if group_id in ("lt-in718-hot-forged", "ono04-hcf-718"):
        composition = "wt% Ni 53.05, Cr 18.03, Mo 3.08, Nb 4.95, Ti 0.96, Al 0.52, C 0.04, Si 0.08, Mn 0.06, P 0.003, S 0.001, Cu 0.02, Co 0.09, B 0.004, balance Fe (Table 1)"
    names = {
        "song26-cucrzr-beam1": "CuCrZr · first electron-beam heating · Song",
        "song26-cucrzr-beam2": "CuCrZr · reheated under vacuum · Song",
        "song26-cucrzr-plate": "CuCrZr · hot plate · Song",
        "bast95-718-rupture": "IN718 · flat pancake · stress rupture · Bast",
        "bast95-718-tmf": "IN718 · forging · in-phase thermal fatigue · Bast",
        "ono04-hcf-718": "IN718 · forged, double aged · fatigue · Ono (2004)",
        "ono06-hcf-718": "IN718 · AMS 5663 forging · 20 K fatigue · Ono (2006)",
        "singh05-cucrzr-pa": "CuCrZr · prime aged · Singh (2005)",
        "singh05-cucrzr-ht1": "CuCrZr · overaged 1 h · Singh (2005)",
        "singh05-cucrzr-ht2": "CuCrZr · overaged 4 h · Singh (2005)",
        "kringe23-cucrzr": "CuCrZr · coated fatigue panel · Kringe",
        "kringe23-cu-hcp": "Cu-HCP · coated fatigue panel · Kringe",
        "allen12-6061-t651": "Al6061-T651 plate · Allen",
        "allen12-5083-h116": "Al5083-H116 · Allen",
        "in718-lpbf-aged-weiss": "IN718 LPBF aged · Weiss (x)",
        "lt-cucrzr-lpbf-ab": "CuCrZr LPBF as-built · Kim",
        "lt-cucrzr-lpbf-da": "CuCrZr LPBF direct aged 500 °C 2 h · Kim",
        "lt-cucrzr-lpbf-sa": "CuCrZr LPBF solution annealed 950 °C · Kim",
        "lt-cucrzr-lpbf-saa": "CuCrZr LPBF solution + aged 950/500 °C · Kim",
    }
    name = names.get(
        group_id, f"{alloy} · {c.route} · {treatment.replace('_', ' ')} · {group_id}"
    )
    if source == "dlr19-dic":
        t, h = group_id.split("-")[-2:]
        name = f"CuCrZr · DIC tension · {t[:-1]} K · {h[:-1]} h · DLR"
    if source == "degroh07":
        name = f"{alloy} · {'HIP' if '-84hip-' in group_id else 'hard-drawn rod'} · {'simulated braze 935 °C' if group_id.endswith('-935') else 'as received'} · NASA"
    return Condition(
        "obs:" + group_id,
        name,
        family(alloy),
        alloy,
        c.route,
        treatment,
        c.state,
        temper=temper,
        form=" | ".join(dict.fromkeys(a.form for a in cs)),
        orientation=orientation,
        surface=surface,
        steps=steps,
        reported_designation=reported,
        composition=composition,
        parameters=params,
        details=" | ".join(dict.fromkeys(a.details for a in cs)),
        sources=source_ids,
        observations=ids,
        compatibility=why,
        evidence_properties=tuple(sorted({visible_key(r) for r in rows})),
        held=sum(r.held for r in rows),
        aliases=tuple(dict.fromkeys((group_id, *ids))),
    )


def entries(db, old):
    grouped = defaultdict(list)
    for r in db.find():
        grouped[r.condition_id].append(r)
    included = {cid for ids in JOINS.values() for cid in ids}
    if len(included) != sum(map(len, JOINS.values())) or not included <= grouped.keys():
        raise DataIntegrityError("Inconsistent condition join")
    units = {**JOINS, **{cid: (cid,) for cid in sorted(grouped.keys() - included)}}
    for key, ids in units.items():
        rows = [r for cid in ids for r in grouped[cid]]
        cs = [db.conditions[cid] for cid in ids]
        info = _info(key, ids, rows, cs)
        parts = []
        for cid in ids:
            by_key = defaultdict(list)
            for r in grouped[cid]:
                by_key[visible_key(r)].append(r)
            for prop, group in sorted(by_key.items()):
                series = _series(info.id, prop, group, old)
                if series:
                    parts.append(series)
        if info.sources[0] in ("el-bam-in718", "ss-bam"):
            from ._resonance import supplement

            info = supplement(info, rows, parts)
        if key == "lt-in718-hot-forged":
            parts.extend(tuple(_ono_ductility(info, parts)))
        if key in ("lt-in718-hot-rolled", "lt-in718-age-hardened"):
            parts.extend(tuple(_nbs_characterization(info, parts)))
        yield info, tuple(parts)


def _ono_ductility(info, parts):
    """Use only the two remaining tensile rows in Table 2, on the same group."""
    from ._publication import Publication

    sha = "d4d93aa697016fe213ae41b5625a1da5639de67c58711114bbd31a04e1510089"
    if (
        {d.key for d in parts} != {"sigma_y", "sigma_uts"}
        or info.sources != ("lt-ono",)
        or any(d.temperatures != (4, 77, 293) or d.source_sha256 != sha for d in parts)
    ):
        raise DataIntegrityError(
            "Review Ono Table 2 against the hot-forged tensile group"
        )
    d = parts[0]
    p = Publication(
        "lt-ono", d.citation, d.source.url, sha, d.rights, d.rights_url, d.doi
    )
    for key, values in (
        ("elongation", (15.3, 12.5, 10.6)),
        ("reduction_of_area", (14.2, 13.1, 14.6)),
    ):
        yield p.data(
            info,
            key,
            values,
            "%",
            "Table 2, p. 343",
            "uniaxial tension, 35 mm gauge, 0.00024 per second initially",
            ts=(4, 77, 293),
            notes="Same forging and tensile table as the strength values. No reported replicate count. Fatigue used separate specimens.",
        )


def _nbs_characterization(info, parts):
    """Companion measurements on the very same NBS specimen or stock."""
    from ._publication import Publication

    weston = info.id == "obs:lt-in718-hot-rolled"
    sha = (
        "d70e3a59362d03c439bab5417b9a33fd25c38163952ed919e868e6840a6c918e"
        if weston
        else "71badecb1a705fdcd117edd629cb689ad81f7d9672102db4b7d45636bdfca36a"
    )
    code = "lt-weston" if weston else "lt-hust"
    if (
        info.sources != (code,)
        or not parts
        or any(d.source_sha256 != sha for d in parts)
    ):
        raise DataIntegrityError(f"Review NBS material characterization for {info.id}")
    d = parts[0]
    p = Publication(
        code,
        d.citation,
        d.source.url.split("#")[0] + ("#page=198" if weston else "#page=2"),
        sha,
        d.rights,
        d.rights_url,
        d.doi,
    )
    if weston:
        yield p.data(
            info,
            "rho",
            8.229,
            "g/cm^3",
            "Table 1, p. 190, 294 K",
            "mass density, method unspecified",
            ts=(294,),
            notes="Hot-rolled 19 mm rod. No thermal correction outside 294 K.",
        )
        yield p.data(
            info,
            "vickers_hardness",
            425,
            "kgf/mm^2",
            "Table 1, p. 190",
            "diamond pyramid hardness at 1 kg load",
            unlocated="temperature unspecified",
            original_values=(425,),
            original_unit="DPH 1 kg",
            notes="Hot-rolled 19 mm rod. The 294 K heading applies only to density.",
        )
    else:
        yield p.data(
            info,
            "rockwell_c",
            39,
            "1",
            "Table 1, p. 270, Inconel 718 row",
            "Rockwell C",
            unlocated="temperature unspecified",
            original_values=(39,),
            original_unit="HRC",
            notes="Age-hardened specimen, 0.06 mm mean grain diameter. Temperature unspecified.",
        )
