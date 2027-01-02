"""One reference material ID per condition. The exact API remains discrete."""

from __future__ import annotations

from dataclasses import replace

from .._immutable import thaw
from .._profiles._series import reference
from ..validation import DataIntegrityError
from ._dataset import Evidence, bind
from ._identity import Condition, alloy_name, attributes, digest, family

# Only these property grids share one reviewed test history over the grid.
# The exact reference remains a discrete table even for these records.
_LINEAR = {
    "curated-public-src:bhandari": {"k"},
    "curated-public-src:krishna-2012": {"k"},
    "curated-public-src:lc-lehmhus": {"E"},
    "curated-public-src:gc-cortis": {"E", "nu", "k"},
    "curated-public-src:ni-718-thermal": {"cp", "rho", "k", "diffusivity"},
}

# Only these three catalog records also have room-temperature, non-numerical
# observations under the very same source ID, surface and test orientation.
_LEHMHUS = {
    f"alsi10mg-lpbf-sr-{degrees}deg": f"lc-lehmhus-{degrees}" for degrees in (0, 45, 90)
}


def _dataset(record, key, owner, original):
    prop = record.curve(key)
    src = prop.source_ref
    x = original if original is not None else reference(record.id, key)
    rows = prop.metadata.get("evidence", ())
    if x.material_ids != (record.id,) or x.source.identifier != src.source_id:
        raise DataIntegrityError(f"Invalid reference binding {record.id}")
    evidence = tuple(
        (
            Evidence(
                row_id=r["row_id"],
                basis=r["basis"],
                locator=r["locator"],
                statistic=r.get("statistic", ""),
                n=int(r["n"]) if r.get("n") else None,
                uncertainty_SI=r.get("uncertainty_SI"),
                uncertainty_kind=r.get("uncertainty_kind", ""),
                original_value=r["value"],
                original_unit=r["unit"],
                original_temperature=r["temperature"],
                temperature_unit=r["temperature_unit"],
                notes=r.get("notes", ""),
                yield_definition=prop.metadata.get("yield_definition", "") or "",
            ),
        )
        for r in rows
    )
    original_t = tuple((float(r["temperature"]), r["temperature_unit"]) for r in rows)
    if original_t and all(unit in {"degF", "degC", "K"} for _, unit in original_t):
        x = replace(x, original_temperatures=original_t)
    if x.method == "linear" and key not in _LINEAR.get(src.source_id, ()):
        raise DataIntegrityError(f"Unreviewed interpolation {src.source_id} · {key}")
    rights_url = src.metadata.get("license_url", "") or (
        "https://www.nist.gov/open/license" if x.equation else ""
    )
    model_hash = digest(thaw(record._properties[key]["model"])) if x.equation else ""
    return bind(
        x,
        owner,
        src.license_notes,
        rights_url=rights_url,
        source_hash_basis=src.metadata.get("sha256_basis", ""),
        model_hash=model_hash,
        citation=src.title,
        doi=src.metadata.get("doi", ""),
        source_sha256=src.metadata.get("sha256", ""),
        evidence=evidence,
    )


def entries(registry, observed, old):
    for mid in sorted(registry.list_canonical_material_ids()):
        m = registry.material(mid)
        meta = m.metadata
        alloy = alloy_name(meta["family"])
        route = meta["route"]
        state = m.condition or "unspecified"
        treatment, temper, steps = attributes(mid, alloy, state)
        code = "ref:" + mid
        data = tuple(
            _dataset(m, key, code, old.get((mid, key)))
            for key in sorted(m.available_properties())
        )
        additional = {}
        srcs = tuple(sorted({d.source.identifier for d in data}))
        if mid in _LEHMHUS:
            oid = _LEHMHUS[mid]
            extra, ambient = observed.pop("obs:" + oid)
            if not (
                meta["condition_id"] == oid
                and extra.state == state
                and extra.orientation == meta["orientation"]
                and extra.surface == meta["surface"]
                and extra.route == route
                and alloy == extra.alloy
                and all(s.endswith(":" + extra.sources[0]) for s in srcs)
            ):
                raise DataIntegrityError(f"Unverified temperature series {mid}")
            additional = {
                "observations": (oid,),
                "evidence_properties": extra.evidence_properties,
                "held": extra.held,
                "parameters": extra.parameters,
            }
            # Keep nominal RT evidence out of the temperature series.
            if any(s.temperatures for s in ambient):
                raise DataIntegrityError(
                    f"Unexpected additional numerical data for {mid}"
                )
            data += tuple(replace(d, owner=code) for d in ambient)
            srcs += extra.sources
        name = f"{alloy} · {route} · {mid}"
        if mid in _LEHMHUS:
            name = f"AlSi10Mg LPBF stress relieved 350 °C · {meta['orientation'].split()[0]} · Lehmhus"
        if mid.endswith("-nist") or data[0].equation:
            name = "NIST · " + mid
        if mid == "in718-lpbf-as-deposited":
            name = "IN718 LPBF as-deposited · Arrizubieta"
        if mid.startswith("grcop-") and mid.endswith("-bhandari"):
            name = f"{alloy} LPBF · Bhandari {mid.split('-')[2]} · HIP unconfirmed"
        if mid == "cucrzr-lpbf-bhandari":
            name = "CuCrZr LPBF solution treated 1000 °C 9 h · Bhandari"
        if mid in {"ss316", "ofhc", "al-6061-t6", "ss304"}:
            aliases = ()
        else:
            aliases = tuple(dict.fromkeys((mid, *m.aliases)))
        if mid == "in718-lpbf-as-deposited":
            aliases += ("IN718 as-deposited", "Inconel 718 as-deposited")
        yield (
            Condition(
                code,
                name,
                family(alloy),
                alloy,
                route,
                treatment,
                state,
                variant=meta.get("process_variant", "") or "",
                temper=temper,
                form=meta.get("form", ""),
                orientation=meta.get("orientation", ""),
                surface=meta.get("surface", ""),
                details=meta.get("details", ""),
                reported_designation=alloy
                if mid in _LEHMHUS or mid.endswith("-zheng")
                else meta.get("reported_grade", ""),
                composition=str(m.composition) if m.composition else "",
                steps=steps,
                sources=srcs,
                references=(mid,),
                aliases=aliases,
                kind="fit" if data[0].equation else "reference",
                compatibility=(
                    "Same Lehmhus condition ID, finish, orientation, source and history. RT remains unlocated."
                    if mid in _LEHMHUS
                    else "One reviewed reference record. No borrowing from a different source condition."
                ),
                **additional,
            ),
            data,
        )
