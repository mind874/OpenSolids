"""Admission of individually reviewed tables and charts in their published units."""

from __future__ import annotations

from dataclasses import dataclass

from .._profiles._series import UNITS, Series, Source
from ..units import UREG, as_array_with_scalar_flag, conversion_factor
from ._dataset import Evidence, bind
from ._identity import Condition, family

CC_BY = "CC BY 4.0. Numeric facts reorganized and converted by OpenSolids. See citation and NOTICE.md."
CC_URL = "https://creativecommons.org/licenses/by/4.0/"


@dataclass(frozen=True, slots=True)
class Publication:
    code: str
    citation: str
    url: str
    sha256: str
    rights: str
    rights_url: str
    doi: str = ""
    hash_basis: str = "Original document"

    def condition(
        self, suffix, name, alloy, route, treatment, state, *, compatibility, **metadata
    ):
        return Condition(
            f"study:{self.code}-{suffix}",
            name,
            family(alloy),
            alloy,
            route,
            treatment,
            state,
            sources=(self.code,),
            compatibility=compatibility,
            **metadata,
        )

    def data(
        self,
        c,
        key,
        values,
        unit,
        where,
        method,
        *,
        ts=(),
        tu="K",
        basis="measured",
        linear=False,
        statistic="",
        n=None,
        uncertainties=None,
        uncertainty_kind="",
        allowance="",
        notes="",
        yield_definition="",
        reference_K=None,
        unlocated="RT",
        specimen_id="",
        original_unit="",
        original_values=(),
    ):
        """Unlocated statements cannot be promoted to a Kelvin point or window."""
        if not isinstance(values, tuple):
            values = (values,)
        if not self.sha256 or self.code not in c.sources or not where or not method:
            raise ValueError("Unverified publication inputs")
        if not ts and (len(values) != 1 or linear):
            raise ValueError("Unlocated results have no numerical temperature support")
        if ts and (len(ts) != len(values) or linear and len(ts) < 2):
            raise ValueError("Mismatched coordinates")
        if uncertainties is not None and (
            len(uncertainties) != len(values) or not uncertainty_kind
        ):
            raise ValueError("Supply the original meaning of every uncertainty")
        if bool(original_unit) != bool(original_values) or (
            original_values and len(original_values) != len(values)
        ):
            raise ValueError("Invalid original units")
        grid = (
            tuple(as_array_with_scalar_flag(UREG.Quantity(ts, tu))[0].tolist())
            if ts
            else ()
        )
        raw = tuple((float(t), tu) for t in ts)
        source = Source(
            self.code,
            c.alloy,
            c.route,
            c.state,
            self.url,
            where,
            notes or c.details or c.state,
            method,
        )
        style = (
            "reported_nominal"
            if not ts
            else "literature"
            if linear
            else "literature_points"
        )
        s = Series(
            source,
            key,
            unit,
            grid,
            values,
            style,
            room=not ts,
            reference_K=reference_K,
            original_temperatures=raw,
            revision=self.sha256,
            input_basis=(basis,) * len(values),
        )
        factor = conversion_factor(unit, UNITS[key])
        evidence = tuple(
            (
                Evidence(
                    basis=basis,
                    locator=where,
                    statistic=statistic,
                    n=n,
                    uncertainty_SI=uncertainties[i] * factor
                    if uncertainties is not None and uncertainties[i] is not None
                    else None,
                    uncertainty_kind=uncertainty_kind,
                    notes=notes,
                    specimen_id=specimen_id,
                    original_value=str((original_values or values)[i]),
                    original_unit=original_unit or unit,
                    original_temperature=str(ts[i]) if ts else unlocated,
                    temperature_unit=tu if ts else "",
                    yield_definition=yield_definition,
                    reading_allowance=allowance,
                ),
            )
            for i in range(len(values))
        )
        return bind(
            s,
            c.id,
            self.rights,
            rights_url=self.rights_url,
            doi=self.doi,
            citation=self.citation,
            source_sha256=self.sha256,
            source_hash_basis=self.hash_basis,
            evidence=evidence,
        )
