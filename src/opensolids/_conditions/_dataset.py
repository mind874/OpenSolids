"""Bound numerical data, independently hashed with their evidence and condition."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field, fields

from .._profiles._series import UNITS, Series
from ..validation import DataIntegrityError
from ._identity import digest


@dataclass(frozen=True, slots=True)
class Evidence:
    """A source statistic or extraction allowance. Never reinterpret a reported ±."""

    row_id: str = ""
    basis: str = ""
    locator: str = ""
    statistic: str = ""
    n: int | None = None
    uncertainty_SI: float | None = None
    uncertainty_kind: str = ""
    notes: str = ""
    specimen_id: str = ""
    original_value: str = ""
    original_unit: str = ""
    original_temperature: str = ""
    temperature_unit: str = ""
    yield_definition: str = ""
    reading_allowance: str = ""
    sampling_restriction: str = ""


@dataclass(frozen=True, slots=True, kw_only=True)
class Dataset(Series):
    owner: str
    rights: str
    rights_url: str = ""
    doi: str = ""
    citation: str = ""
    source_sha256: str = ""
    source_hash_basis: str = ""
    model_hash: str = ""
    evidence: tuple[tuple[Evidence, ...], ...] = ()
    points_only: bool = False
    relative_uncertainty: float | None = None
    relative_uncertainty_kind: str = ""
    component_id: str = ""
    component_hash: str = ""
    numerical_hash: str = field(init=False)
    dataset_hash: str = field(init=False)

    def __post_init__(self):
        if (
            not self.owner
            or not self.rights
            or self.proxy
            or (self.room and self.temperatures)
        ):
            raise DataIntegrityError(
                "Datasets require a condition and source terms, without ambient fallback"
            )
        if (self.relative_uncertainty is not None) != bool(
            self.relative_uncertainty_kind
        ) or (
            self.relative_uncertainty is not None
            and (
                (not self.coefficients and self.origin != "survey_model")
                or any(
                    e.uncertainty_SI is not None
                    for group in self.evidence
                    for e in group
                )
                or type(self.relative_uncertainty) not in (int, float)
                or not 0 < self.relative_uncertainty < 1
            )
        ):
            raise DataIntegrityError(
                "A relative uncertainty requires one documented fit or survey band"
            )
        if self.evidence and len(self.evidence) != len(self.values):
            raise DataIntegrityError("Unaligned evidence")
        if (
            self.row_ids
            and tuple(tuple(e.row_id for e in group) for group in self.evidence)
            != self.row_ids
        ):
            raise DataIntegrityError("Missing evidence for bound values")
        if self.points_only and (self.equation or self.coefficients):
            raise ValueError("An equation has no tabulated test points")
        for group in self.evidence:
            for e in group:
                if e.uncertainty_SI is not None and (
                    not math.isfinite(e.uncertainty_SI) or e.uncertainty_SI < 0
                ):
                    raise DataIntegrityError("Invalid reported uncertainty")
        if self.equation != bool(self.model_hash):
            raise DataIntegrityError("An equation requires its exact model hash")
        if not self.revision:
            raise DataIntegrityError("Unversioned condition dataset")
        Series.__post_init__(self)
        numeric = digest(
            [
                self.key,
                self.unit,
                self.temperatures,
                self.values,
                self.reference_K,
                self.method,
                self.breakpoints_K,
                self.coefficients,
                self.model_hash,
                self.source.material if self.method == "handbook" else None,
            ]
        )
        object.__setattr__(self, "numerical_hash", numeric)
        payload = {f.name: getattr(self, f.name) for f in fields(self) if f.init}
        if self.lower_95_model:
            payload["lower_95_model"] = self.lower_95_model
        payload["source"] = asdict(self.source)
        payload["evidence"] = [[asdict(e) for e in group] for group in self.evidence]
        object.__setattr__(self, "dataset_hash", digest(payload))

    @property
    def method(self):
        if self.points_only and self.temperatures:
            return "point"
        return Series.method.fget(self)

    @property
    def basis(self):
        return tuple(dict.fromkeys(self.input_basis)) or (self.origin,)

    @property
    def lower_95_model(self):
        if self.origin == "ellis_fit":
            from ._ellis import validate

            return validate(self).limit()
        return None

    def lower_95(self, value, temperature, target):
        """Keep a published one-sided limit separate from ± uncertainties."""
        from ..units import conversion_factor

        model = self.lower_95_model
        if model is None:
            return None
        poly = 0.0
        for coeff in reversed(model["polynomial_K"]):
            poly = poly * temperature + coeff
        spread = model["multiplier"] * math.hypot(model["constant"], poly)
        return float(value - spread * conversion_factor(self.unit, target))

    @property
    def selection_keys(self):
        """The offset-specific view reuses the reported series and its original hash."""
        if self.key == "sigma_y" and self.origin == "ellis_fit":
            return ("sigma_y", "sigma_y_02")
        if (
            self.key == "sigma_y"
            and self.evidence
            and all(
                group
                and all(
                    e.yield_definition in {"0.2% proof strength", "0.2% offset"}
                    for e in group
                )
                for group in self.evidence
            )
        ):
            return ("sigma_y", "sigma_y_02")
        return (self.key,)

    @property
    def units(self):
        return UNITS[self.key]


def bind(s, owner, rights, **metadata):
    data = {f.name: getattr(s, f.name) for f in fields(Series)}
    # Fixed numbers with no test temperature remain available as nominal
    # statements only. Never turn one into a finite interval of support.
    data.update(
        owner=owner, room=not s.temperatures, proxy="", rights=rights, **metadata
    )
    return Dataset(**data)
