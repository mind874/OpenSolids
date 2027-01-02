"""Shared construction of pinned source-specific observation packs."""

from __future__ import annotations

from decimal import Decimal as D
from hashlib import sha256

if __package__:
    from ._storage import _ORDER, _ROW_KEY, canonical, checked_id, validate_links
else:  # Standalone source-audit tools need no runtime installation.
    from _storage import _ORDER, _ROW_KEY, canonical, checked_id, validate_links


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def numeric_reference(value):
    return (
        isinstance(value, (float, int))
        and not isinstance(value, bool)
        and 0 < value < float("inf")
    )


class ObservationRows:
    """Keep original text, decimal conversion and provenance coupled to each row."""

    def __init__(self, track, scales, holds):
        self.track, self.scales, self.holds = track, scales, holds
        self.tables = {name: [] for name in _ORDER}
        self.tables["holds"] = [{"rule": k, "reason": v} for k, v in holds.items()]
        self.details, self.credits, self.support = {}, {}, {}

    def condition(
        self,
        cid,
        material,
        route,
        state,
        form,
        details,
        *,
        orientation="unknown",
        reported=None,
    ):
        self.tables["conditions"].append(
            {
                "condition_id": cid,
                "family": material,
                "grade": material,
                "material": reported or material,
                "route": route,
                "state": state,
                "form": form,
                "orientation": orientation,
                "details": details,
                "track": self.track,
            }
        )

    def add(
        self,
        sid,
        cid,
        prop,
        value,
        unit,
        *,
        locator,
        method,
        history,
        notes,
        basis="measured",
        statistic="reported value",
        temp="",
        temp_unit="degC",
        spread="",
        kind="",
        n="",
        hold="",
        flags=(),
        specimen=None,
        reference=None,
        block=None,
        steps=(),
    ):
        target, scale = self.scales[unit]
        require(isinstance(value, str) and D(value).is_finite(), locator)
        if prop == "eps_th":
            require(
                numeric_reference(reference) and D(value) * scale > -1,
                f"Invalid strain or reference at {locator}",
            )
        else:
            require(D(value) > 0, locator)
        require(bool(spread) == bool(kind) and (not spread or D(spread) >= 0), locator)
        require(not hold or hold in self.holds, locator)
        disputed = "unit disputed" in flags
        require(not disputed or bool(hold), "Unresolved units require a hold")
        numeric = temp not in ("", "RT")
        require(temp_unit in ("degC", "degF", "K"), locator)
        kelvin = None
        if numeric:
            temperature = D(temp)
            if temp_unit == "degF":
                temperature = round((temperature - 32) * 5 / 9, 12)
            kelvin = float(
                temperature if temp_unit == "K" else temperature + D("273.15")
            )
        if not numeric and "nonisothermal" not in flags:
            flags = (
                *flags,
                "room temperature label" if temp else "temperature unknown",
            )
        row = {
            "source_id": sid,
            "condition_id": cid,
            "track": self.track,
            "csv_row": None,
            "property": prop,
            "value": value,
            "unit": unit,
            "uncertainty": spread,
            "uncertainty_kind": kind,
            "statistic": statistic,
            "n": n,
            "basis": basis,
            "temperature": temp,
            "temperature_unit": temp_unit if numeric else "",
            "T_K": kelvin,
            "value_SI": None if disputed else float(D(value) * scale),
            "unit_SI": target,
            "uncertainty_SI": float(D(spread) * scale)
            if spread and not disputed
            else None,
            "reference_K": reference,
            "expansion_kind": "axial strain" if reference is not None else "",
            "locator": locator,
            "notes": notes,
            "flags": "|".join(flags),
            "hold_ids": hold,
        }
        row["row_id"] = sha256(canonical([row[k] for k in _ROW_KEY])).hexdigest()[:24]
        uid = checked_id(row)
        self.tables["observations"].append(row)
        self.tables["screening"].append({"row_id": uid, "split_block": block or sid})
        if hold:
            self.tables["row_holds"].append({"row_id": uid, "rule": hold})
        self.details[uid] = {
            "method": method,
            "history": history,
            "transformations": list(steps),
        }
        if specimen:
            self.details[uid]["specimen_id"] = specimen
        return uid

    def result(self):
        validate_links(self.tables)
        return {
            "tables": self.tables,
            "row_details": self.details,
            "credits": self.credits,
            "support": self.support,
        }
