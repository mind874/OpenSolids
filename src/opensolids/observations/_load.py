"""Create an immutable record graph from a digest-pinned local snapshot."""

from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
from importlib.resources import files
from pathlib import Path
from types import MappingProxyType

from .._immutable import freeze
from ..validation import DataIntegrityError, strict_json
from ._pins import EXPERIMENTAL_SHA256, PILOT_SHA256, RESEARCH_SHA256
from ._records import Condition, Observation, Source
from ._storage import IntegrityError, checked_id, snapshot, validate_links

_ALLOY = "el-bam-in718"
_FATIGUE_ID = "f2bd19ae58cf6cff76a31db6"
_EMPTY = freeze({})
_ORIGINAL = (
    "temperature",
    "temperature_unit",
    "value",
    "unit",
    "n",
    "uncertainty",
    "uncertainty_kind",
)


def _pack_bytes(filename: str) -> bytes:
    try:
        return files(__package__).joinpath(*filename.split("/")).read_bytes()
    except OSError as exc:
        raise IntegrityError(
            f"Observation pack {filename} missing or unreadable"
        ) from exc


def _object(raw):
    try:
        data = strict_json(raw)
    except DataIntegrityError as exc:
        raise IntegrityError("Invalid observation JSON") from exc
    if not isinstance(data, dict):
        raise IntegrityError("Expected an observation JSON object")
    return data


def _pack(filename, digest):
    raw = _pack_bytes(filename)
    if sha256(raw).hexdigest() != digest:
        raise IntegrityError(f"Digest mismatch for {filename}")
    return _object(raw)


def _conditions(tables):
    result = {}
    for row in tables["conditions"]:
        data = dict(row)
        data["reported_material"] = data.pop("material")
        # Keep dual grades and broad copper comparisons out of the exact-family query.
        data["material"] = data.pop("family")
        result[row["condition_id"]] = Condition(**data)
    return MappingProxyType(result)


def _method(source_id, row, loading):
    if source_id in (_ALLOY, "ss-bam"):
        return {
            "E": "dynamic_flexural",
            "shear_modulus": "dynamic_torsional",
            "rho": "mass_and_dimensions",
        }.get(row["property"])
    if source_id == "dur-bam":
        return "total_strain_fatigue"
    if source_id in {
        "cp-pacheco",
        "aa-hosseini",
        "lc-lehmhus",
        "lc-zheng",
        "ni-718-surface",
    }:
        if row["property"] == "modulus_of_toughness":
            return "tensile_curve_integral"
        if row["property"] in {"E", "sigma_y", "sigma_uts", "elongation"}:
            return "uniaxial_tensile"
    return loading.get("mode")


def _transformations(row):
    steps = []
    if row["source_id"] == _ALLOY:
        steps.append(
            "Published dynamic modulus. Method limit scaled by modulus using 24 °C or elevated-temperature bounds."
        )
    if row["row_id"] == _FATIGUE_ID:
        steps.append(
            "Graphical stress criterion. Strain amplitude is half the signed-limit range. Radius sensor extrema retained separately."
        )
    if row["T_K"] is not None:
        steps.append(
            f"Absolute {row['temperature_unit']} to K, grouped at 12 decimal places."
        )
    if row["value_SI"] is None:
        steps.append("SI value withheld because source units are disputed.")
    else:
        steps.append(
            f"{row['unit']} to {row['unit_SI']} for value and any uncertainty using the ledger scale."
        )
    return tuple(steps)


def _history(row, fatigue):
    if row["row_id"] == _FATIGUE_ID:
        return fatigue
    if row["source_id"] == _ALLOY:
        return freeze(
            {
                "method_limit_pct": int(row["uncertainty_kind"].split("%", 1)[0]),
                "temperature_chain_limit_K": 10,
                "methods_doi": "10.1038/s41597-023-02387-6",
                "interpretation": (
                    "One bar. Heating in vacuum. The method limit is an upper bound. "
                    "It does not measure scatter or specify a confidence level. "
                    "Elevated-temperature limits were applied to all setpoints above 24 °C. "
                    "No static tensile modulus or isotropic tensor was established."
                ),
            }
        )
    if row["source_id"] == "ss-bam" and row["property"] in {"E", "shear_modulus"}:
        flexural = row["property"] == "E"
        return freeze(
            {
                "methods_doi": "10.1038/s41597-023-02387-6",
                "temperature_chain_limit_K": 10,
                "room_temperature_method_limit_pct": 1 if flexural else 3,
                "high_temperature_method_limit_pct": 3 if flexural else 5,
                "interpretation": (
                    "Dynamic resonance on one bar. The methods paper reports these upper bounds "
                    "without a transition temperature. No per-row uncertainty was assigned. "
                    "Do not infer tensile stiffness, independent replicates or an elastic tensor."
                ),
            }
        )
    return _EMPTY


def _catalog(pack, digest, name, *, tables=None):
    """Build a catalog only after the caller has verified the exact pack bytes."""
    from ._query import Catalog

    if tables is None:
        tables = pack["tables"]
    validate_links(tables)
    details = freeze(pack.get("row_details", {}))
    sources = MappingProxyType(
        {
            s["source_id"]: Source(
                **s, attribution=freeze(pack["credits"].get(s["source_id"], {}))
            )
            for s in tables["sources"]
        }
    )
    conditions = _conditions(tables)
    rules = {h["rule"]: h["reason"] for h in tables["holds"]}
    holds = defaultdict(dict)
    for h in tables["row_holds"]:
        holds[h["row_id"]][h["rule"]] = rules[h["rule"]]
    loads = {
        (r["source_id"], r["condition_id"], r["locator"]): r for r in tables["loading"]
    }
    chemistry = {
        (r["source_id"], r["condition_id"]): freeze(r) for r in tables["chemistry"]
    }
    blocks = {r["row_id"]: r["split_block"] for r in tables["screening"]}
    support = freeze(pack["support"])
    history = freeze(pack.get("history", {}))
    observations = {}
    for row in tables["observations"]:
        uid = checked_id(row)
        detail = details.get(uid, _EMPTY)
        held = holds.get(uid, {})
        if sorted(filter(None, row["hold_ids"].split("|"))) != sorted(held):
            raise IntegrityError(f"Inconsistent holds for {uid}")
        sid, cid, loc = row["source_id"], row["condition_id"], row["locator"]
        loaded = loads.get((sid, cid, loc), {})
        loading = freeze(_object(loaded["details_json"])) if loaded else _EMPTY
        event = loaded.get("event_observed")
        if event is not None and (type(event) is not int or event not in (0, 1)):
            raise IntegrityError(f"Invalid event status for {uid}")
        flags = tuple(filter(None, row["flags"].split("|")))
        if (event == 0) != ("right censored" in flags):
            raise IntegrityError(f"Censoring status disagrees for {uid}")
        specimen = detail.get("specimen_id") or loading.get("specimen_id")
        if sid in (_ALLOY, "ss-bam"):
            specimen = loc.split("!", 1)[0]
        deps = {sid, *detail.get("dependencies", ())}
        for key in ("protocol_source_id", "status_source_id"):
            if key in loading:
                deps.add(loading[key])
        if not deps.issubset(sources):
            raise IntegrityError(f"Missing source dependency for {uid}")
        temp_kind = (
            "numeric"
            if row["T_K"] is not None
            else ("RT" if row["temperature"] == "RT" else "unknown")
        )
        observations[uid] = Observation(
            pack_id=name,
            revision=digest,
            query=_EMPTY,
            source=sources[sid],
            condition=conditions[cid],
            row_id=uid,
            track=row["track"],
            csv_row=row["csv_row"],
            locator=loc,
            specimen_id=specimen,
            property=row["property"],
            method=detail.get("method") or _method(sid, row, loading),
            basis=row["basis"],
            statistic=row["statistic"],
            n=int(row["n"]) if row["n"] else None,
            original=freeze({k: row[k] for k in _ORIGINAL}),
            T_K=row["T_K"],
            temperature_kind=temp_kind,
            value=float(row["value"]),
            unit=row["unit"],
            value_SI=row["value_SI"],
            unit_SI=row["unit_SI"],
            uncertainty=float(row["uncertainty"]) if row["uncertainty"] else None,
            uncertainty_SI=row["uncertainty_SI"],
            uncertainty_kind=row["uncertainty_kind"],
            expansion_kind=row["expansion_kind"],
            reference_K=row["reference_K"],
            notes=row["notes"],
            flags=flags,
            holds=freeze(held),
            review_status="hold"
            if held
            else (
                "research_only"
                if name
                in (
                    "local-research",
                    "local-graham-king",
                    "local-pereira",
                    "local-oliveira",
                )
                else "observation_only"
            ),
            event_observed=None if event is None else bool(event),
            life_unit=loaded.get("life_unit"),
            loading=loading,
            history=detail.get("history") or _history(row, history),
            chemistry=chemistry.get((sid, cid), _EMPTY),
            split_block=blocks[uid],
            dependencies=tuple(sorted(deps)),
            # Raw files are specimen-specific for fatigue. Do not attach the
            # interrupted specimen's cycle file to the rest of the campaign.
            support=detail.get(
                "support",
                support.get(sid, ()) if sid != "dur-bam" or uid == _FATIGUE_ID else (),
            ),
            transformations=detail.get("transformations", ()) + _transformations(row),
        )
    if "row_details" in pack:
        # The historical archive reuses the pilot annotations. Require the
        # whole pinned pilot, with no annotations for unrelated archive rows.
        expected = (
            {r["row_id"] for r in pack["tables"]["observations"]}
            if name == "local-research"
            else observations.keys()
        )
        if details.keys() != expected or not details.keys() <= observations.keys():
            raise IntegrityError("Annotations do not match the observation IDs")
    return Catalog(
        name,
        digest,
        sources,
        conditions,
        freeze(tables["source_links"]),
        MappingProxyType(observations),
    )


def pilot():
    """Open the packaged, pinned CC BY 4.0 BAM observations. No provider activation."""
    return _catalog(_pack("pilot.json", PILOT_SHA256), PILOT_SHA256, "bam-pilot")


def experimental():
    """Open six additional CC BY 4.0 experiments, preserving all holds."""
    return _catalog(
        _pack("experimental.json", EXPERIMENTAL_SHA256),
        EXPERIMENTAL_SHA256,
        "experimental",
    )


def open_research(path: str | Path):
    """Validate and snapshot the 5,720-row local research index. Never falls back to a pack."""
    if path is None:
        raise IntegrityError("A local database path is required")
    tables, digest = snapshot(path)
    if digest != RESEARCH_SHA256:
        raise IntegrityError(
            "Evidence digest mismatch. Use the matching research snapshot."
        )
    return _catalog(
        _pack("pilot.json", PILOT_SHA256), digest, "local-research", tables=tables
    )
