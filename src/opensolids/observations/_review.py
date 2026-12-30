"""Apply documented review decisions to a pinned historical snapshot in memory."""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from hashlib import sha256
from types import MappingProxyType

from .._immutable import freeze
from ._query import Catalog
from ._storage import IntegrityError, canonical

# Original identifiers remain stable. Every bundled decision is pinned separately.
_CONFLICT = "cv-mono-c101"
_CONFLICT_REASON = (
    "The compilation assigns the closest UNS grade. A matching stock description identifies "
    "Copper 102. Chemistry and gauge length also conflict. Do not assign this bar to either grade."
)
_CONDUCTOR = "cp-110-h02"
_CONDUCTOR_REASON = (
    "The salvaged conductor has no certificate. The specimen description and lower plot heading "
    "in BNL Figure 4 conflict. Verify the stock and temper against original records."
)
# Edition-specific decisions for the local archive, keyed by immutable row ID.
# Restrict the hold to the affected quantity, test or measuring method.
_LOCAL_HOLDS = {
    "cortis-water": (
        "gc-cortis",
        (
            "Table 3 depends on the Archimedes bath. Section 2.1 prints a suspect water "
            "density. Confirm the actual balance setting. 22 °C is an approximate bath "
            "temperature and the three weighings are repeats on one cube."
        ),
        (
            "bf2fd39421fe349594bb5400",
            "297db4ba1206b114a6d056bd",
            "24012ca16adf01199886e5d8",
            "4abdbb707e062414714b257c",
            "053b64bcd6999632457b8459",
            "ac304f3158ab93e3c9bd51c0",
            "3a22bb266d0c09ccba387376",
            "72f842372fe3ca00e88c3399",
            "9291a1564514fdeed72b13de",
        ),
    ),
    "ornl-elongation-neck": (
        "ss-ornl78",
        (
            "Table 5 footnote b. The two-inch gauge missed the neck because the specimen "
            "fractured off center. Keep this elongation out of comparisons."
        ),
        (
            "740eca11254d1dbfb4b2988e",
            "790a524c2dfe231b7fa26880",
            "0c37e8ed311532b17624bf0c",
            "c37a5b6e4208d777e0657954",
        ),
    ),
    "ornl-temperature": (
        "ss-ornl78",
        (
            "Table 6 test 17365. The printed 315 °C and 598 °F follow a separate 316 °C "
            "test and depart from the nominal sequence. Confirm the test log."
        ),
        ("4b5e45321db3839971f78dfc", "4bec037357b1ab1177b0af10"),
    ),
    "ornl-yield-units": (
        "ss-ornl78",
        (
            "Table 7 test 15455. The printed MPa and ksi yield values disagree beyond "
            "rounding. Preserve the MPa entry and request the original test record."
        ),
        ("72bb0165999fb491cae2b591",),
    ),
    "ornl-gauge-fracture": (
        "ss-ornl78",
        (
            "Table 8 test 17615. The specimen broke at gauge marks. Review the test "
            "history before interpreting either strength. The authors did not invalidate this test."
        ),
        ("25d8a2fb761b2dd512172849", "74e0b1dbac4963775606e992"),
    ),
    "sandia-fdtr-comparison": (
        "ss-sandia",
        (
            "Table 1 lists a central heat capacity below the conventional interval. "
            "Section 3.1 describes it as higher. Table 3 error overlaps the interval. "
            "The test temperature is unspecified."
        ),
        ("a056922c59059874ed5636a8",),
    ),
}
_LOCAL_NOTES = {
    "686c79381507ea9bf21690b0": (
        "ss-mines-th",
        (
            "DSC result for SS-P2 in Table III. No test direction given for heat capacity. "
            "Table II reports directional diffusivity only."
        ),
    ),
    "641085fcdffc0463e8ce1f3d": (
        "lc-xie",
        (
            "Approximate Archimedes density used in the conductivity calculation. "
            "Test temperature, coupon link and uncertainty are unspecified. Calculation context only."
        ),
    ),
}
_CLEARED = {
    "ht-avila": (
        "ss316l-avila",
        "721677a24a9707b79ecb8790e95001cd31b3c8f76c814d497c86dfae991f119f",
    ),
}


def _validate_update(old, latest):
    # Different quantities must never be collapsed on a shared ID.
    identity = (
        "source_id",
        "condition_id",
        "property",
        "locator",
        "value",
        "unit",
        "T_K",
        "temperature_kind",
        "statistic",
    )
    if any(getattr(old, key) != getattr(latest, key) for key in identity):
        raise IntegrityError(f"Conflicting measurement for {latest.row_id}")
    lost = old.holds.keys() - latest.holds.keys()
    if lost:
        approval = _CLEARED.get(old.source_id)
        if (
            approval is None
            or lost != {approval[0]}
            or latest.source.sha256 != approval[1]
        ):
            raise IntegrityError(f"Missing hold for {latest.row_id}")


def _local_decisions(archive, packaged):
    decisions = {}

    def check(uid, sid):
        row = archive._rows.get(uid)
        if row is None or row.source_id != sid or uid in packaged._rows:
            raise IntegrityError(f"Review the local decision for {uid}")

    for rule, (sid, reason, identifiers) in _LOCAL_HOLDS.items():
        for uid in identifiers:
            check(uid, sid)
            decisions.setdefault(uid, {})[rule] = reason
    for uid, (sid, _) in _LOCAL_NOTES.items():
        check(uid, sid)
    return decisions


def reconcile(archive: Catalog, packaged: Catalog) -> Catalog:
    """Use reviewed rows where available. Keep raw-only records marked as research."""
    if archive.pack_id != "local-research" or packaged.pack_id != "bundled":
        raise IntegrityError(
            "A verified local research snapshot and bundled catalog are required"
        )
    rules = {
        "archive": archive.revision,
        "bundled": packaged.revision,
        "c101-stock-identity": _CONFLICT_REASON,
        "bnl-conductor-identity": _CONDUCTOR_REASON,
        "clearance": _CLEARED,
        "local_holds": _LOCAL_HOLDS,
        "local_notes": _LOCAL_NOTES,
    }
    decisions = _local_decisions(archive, packaged)
    revision = sha256(canonical(rules)).hexdigest()
    sources = {**archive.sources, **packaged.sources}
    conditions = {**archive.conditions, **packaged.conditions}
    conditions[_CONFLICT] = replace(
        archive.conditions[_CONFLICT],
        material="Copper grade unresolved",
        grade="C10100 or C10200 unresolved",
        details=archive.conditions[_CONFLICT].details + " " + _CONFLICT_REASON,
    )
    changes = Counter()
    results = dict(packaged._rows)
    for uid, original in archive._rows.items():
        if uid in results:
            if original.condition_id in (_CONFLICT, _CONDUCTOR):
                raise IntegrityError(
                    f"Unresolved copper identity {uid} in packaged observations"
                )
            _validate_update(original, results[uid])
            continue
        cid = original.condition_id
        holds = dict(original.holds)
        holds.update(decisions.get(uid, {}))
        if cid == _CONFLICT:
            holds["c101-stock-identity"] = _CONFLICT_REASON
            changes[cid] += 1
        elif cid == _CONDUCTOR:
            holds["bnl-conductor-identity"] = _CONDUCTOR_REASON
            changes[cid] += 1
        results[uid] = replace(
            original,
            pack_id="local-review",
            revision=revision,
            condition=conditions[cid],
            source=sources[original.source_id],
            notes=_LOCAL_NOTES[uid][1] if uid in _LOCAL_NOTES else original.notes,
            holds=freeze(holds),
            review_status="hold" if holds else "research_only",
        )
    if changes != {_CONFLICT: 15, _CONDUCTOR: 31}:
        raise IntegrityError("Unexpected copper review population")
    links = tuple(archive.source_links) + tuple(
        x for x in packaged.source_links if x not in archive.source_links
    )
    return Catalog(
        "local-review",
        revision,
        MappingProxyType(dict(sorted(sources.items()))),
        MappingProxyType(dict(sorted(conditions.items()))),
        links,
        MappingProxyType(dict(sorted(results.items()))),
    )
