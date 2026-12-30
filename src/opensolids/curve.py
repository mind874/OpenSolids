from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from functools import lru_cache
from math import isclose, isfinite
from tokenize import TokenError
from typing import Any

import numpy as np
import pint
from numpy.polynomial import polynomial as poly

from ._immutable import freeze
from ._numeric import affected, decimal_float, number
from ._temperature import MissingTemperature, input_scale, preserve_sides
from .models import (
    BranchCondition,
    DiscreteModel,
    LogPolynomialModel,
    PiecewiseBranch,
    PiecewiseModel,
    PolynomialModel,
    SqrtRationalLog10Model,
    TabularModel,
)
from .models._base import NumericModel
from .policies import _preflight, validate_policy
from .types import SourceRef
from .units import (
    CANONICAL_UNITS,
    UREG,
    as_array_with_scalar_flag,
    conversion_factor,
    restore_scalar_if_needed,
)
from .validation import (
    _IDENTITY_FIELDS,
    DataIntegrityError,
    _metadata,
    _validate_identity,
    is_active,
    source_dependencies,
    source_graph,
)

_POSITIVE = {"k", "cp", "rho", "diffusivity", "E", "sigma_y", "sigma_uts"}

_EQUATIONS = {
    "polynomial": PolynomialModel,
    "log_polynomial": LogPolynomialModel,
    "sqrt_rational_log10": SqrtRationalLog10Model,
}
_DIRECT_MODELS = dict(
    _EQUATIONS, discrete=DiscreteModel, tabular=TabularModel, piecewise=PiecewiseModel
)


def _check_values(key, T, values, scale):
    try:
        with np.errstate(all="raise"):
            si = values if scale == 1 else values * scale
    except ArithmeticError as exc:
        raise ValueError(f"Cannot represent {key} in SI units") from exc
    bad = ~np.isfinite(si)
    if key in _POSITIVE:
        bad |= si <= 0
    if key == "eps_th":
        bad |= si <= -1
    if bad.any():
        raise ValueError(f"Invalid {key} model output at {affected(T, bad)} K")


def _validate_domain(model, intervals, key, scale, *, extended=False):
    if isinstance(model, PiecewiseModel):
        for branch, group in model.segments(intervals):
            _validate_domain(branch.model, group, key, scale)
        return

    if isinstance(model, DiscreteModel):
        grid = model.temperatures
        if intervals != [(grid[0], grid[-1])]:
            raise ValueError(
                "Discrete bounds must match the first and last measurement"
            )
        _check_values(key, grid, model.values, scale)
        return

    if isinstance(model, TabularModel):
        _check_values(key, model.T, model.y, scale)

    for lo, hi in intervals:
        if model.requires_positive_temperature and lo <= 0:
            raise ValueError("Logarithmic models require strictly positive temperature")
        if isinstance(model, SqrtRationalLog10Model):
            model.validate_interval(lo, hi)
        if (
            isinstance(model, TabularModel)
            and not extended
            and (model.T[0] > lo or model.T[-1] < hi)
        ):
            raise ValueError("Tabular grid does not cover the declared domain")
        test = np.array([lo, hi])
        if (
            isinstance(model, (PolynomialModel, LogPolynomialModel))
            and len(model.coefficients) > 1
        ):
            # Check extrema as well as endpoints. Runtime checks still cover
            # individual evaluations, including cancellation between terms.
            try:
                with np.errstate(over="raise", divide="raise", invalid="raise"):
                    roots = poly.polyroots(poly.polyder(model.coefficients)).real
                    log = isinstance(model, LogPolynomialModel)
                    a, b = np.log10(test) if log else test
                    interior = roots[(roots > a) & (roots < b)]
                    test = np.r_[test, np.power(10.0, interior) if log else interior]
            except (np.linalg.LinAlgError, ArithmeticError) as exc:
                raise ValueError("Could not verify polynomial domain") from exc
        _check_values(key, test, model._checked_values(test), scale)


def _reported_number(value, label):
    # Original evidence fields may preserve a decimal as printed. Runtime
    # temperature input and normalized (SI) fields remain strictly numeric.
    if isinstance(value, str):
        return decimal_float(value, f"reported {label}")
    return number(value, label)


@lru_cache(maxsize=512)
def _reported_kelvin(t: float, unit: str) -> tuple[float, str | None]:
    try:
        query = UREG.Quantity(t, unit)
        values, _ = as_array_with_scalar_flag(query)
    except (
        pint.errors.PintError,
        ArithmeticError,
        ValueError,
        TypeError,
        TokenError,
        SyntaxError,
        AssertionError,
    ) as exc:
        raise ValueError(f"Invalid reported temperature unit {unit!r}") from exc
    return values.item(), input_scale(query)


def _validate_original(row, t, key):
    coordinate = (None, None)
    if "temperature" in row or "temperature_unit" in row:
        unit = row.get("temperature_unit")
        value = _reported_number(row.get("temperature"), "temperature")
        if not isinstance(unit, str) or not unit.strip():
            raise ValueError(f"Invalid temperature unit for {row['row_id']}")
        kelvin, scale = _reported_kelvin(value, unit)
        if kelvin != t:
            raise ValueError(f"Original temperature mismatch for {row['row_id']}")
        coordinate = (value, scale)
    printed_error = row.get("uncertainty") not in ("", None)
    if printed_error and (
        "unit" not in row or "value" not in row or row.get("uncertainty_SI") is None
    ):
        raise ValueError(f"Incomplete reported uncertainty for {row['row_id']}")
    if "value" in row or "unit" in row:
        target_unit = CANONICAL_UNITS[key] if key is not None else row.get("unit_SI")
        factor = conversion_factor(row.get("unit"), target_unit)
        for column in ("value", "uncertainty"):
            if column == "uncertainty" and not printed_error:
                continue
            target = row.get(column + "_SI")
            raw = _reported_number(row.get(column), column)
            converted = raw * factor
            if (
                not isfinite(converted)
                or (raw and converted == 0)
                or not isclose(converted, target, rel_tol=1e-13)
            ):
                raise ValueError(f"Original {column} mismatch for {row['row_id']}")
    return coordinate


def _validate_evidence(model: DiscreteModel, metadata, key, scale):
    if "evidence" not in metadata:
        return ()
    rows = metadata["evidence"]
    if not isinstance(rows, tuple) or len(rows) != len(model.temperatures):
        raise ValueError("Expected one evidence row per discrete temperature")
    seen = set()
    coordinates = []
    for row, t, y in zip(rows, model.temperatures, model.values):
        if not isinstance(row, Mapping) or not is_active(row):
            raise ValueError("Expected a discrete evidence mapping")
        if "evidence" in row or "evidence" in _metadata(row):
            raise DataIntegrityError("Nested point evidence is ambiguous")
        row_id = row.get("row_id")
        if not isinstance(row_id, str) or not row_id.strip() or row_id in seen:
            raise ValueError("Expected distinct nonempty evidence row IDs")
        seen.add(row_id)
        if number(row.get("T_K"), "evidence T_K") != t:
            raise ValueError(f"Evidence temperature mismatch for {row_id}")
        if key and conversion_factor(row.get("unit_SI"), CANONICAL_UNITS[key]) != 1:
            raise ValueError(f"Evidence unit mismatch for {row_id}")
        if not np.isclose(
            number(row.get("value_SI"), "value_SI"), y * scale, rtol=1e-14, atol=0
        ):
            raise ValueError(f"Evidence value mismatch for {row_id}")
        if row.get("uncertainty_SI") is not None:
            number(row["uncertainty_SI"], "uncertainty_SI", minimum=0)
        coordinates.append(_validate_original(row, t, key))
    return tuple(coordinates)


@dataclass(frozen=True, slots=True, eq=False)
class PropertyCurve:
    property_key: str
    units: str
    model: NumericModel
    model_type: str
    valid_T_min: float
    valid_T_max: float
    recommended_T_min: float | None
    recommended_T_max: float | None
    source_ref: SourceRef | None
    reference_temperature: float | None = None
    metadata: Mapping[str, Any] | None = None
    extrapolation_T_min: float | None = None
    extrapolation_T_max: float | None = None
    dependencies: tuple[str, ...] = ()
    _guard: Callable[[], None] | None = field(default=None, repr=False, compare=False)
    _scale: float = field(init=False, repr=False)
    _positive: bool = field(init=False, repr=False)

    def __post_init__(self):
        key = self.property_key
        if key is not None and (not isinstance(key, str) or key not in CANONICAL_UNITS):
            raise ValueError(f"Unknown property: {key}")
        if not isinstance(self.model, NumericModel):
            raise TypeError("Expected a numeric model")
        _, inherited_guard = self.model._context
        if inherited_guard is not None and self._guard is None:
            object.__setattr__(self, "_guard", inherited_guard)
        if self.dependencies:
            if self.model_type != "derived" or not hasattr(self.model, "domains"):
                raise ValueError("Only derived curves can specify operand dependencies")
            object.__setattr__(self, "dependencies", tuple(self.dependencies))
        elif not isinstance(self.model_type, str) or _DIRECT_MODELS.get(
            self.model_type
        ) is not type(self.model):
            raise ValueError("Model type does not match the supplied representation")
        scale = conversion_factor(self.units, CANONICAL_UNITS.get(key, self.units))
        object.__setattr__(self, "_scale", scale)
        if self.metadata is not None and not isinstance(self.metadata, Mapping):
            raise ValueError("Curve metadata requires a mapping")
        object.__setattr__(self, "metadata", freeze(self.metadata or {}))
        if "evidence" in self.metadata and not isinstance(self.model, DiscreteModel):
            raise DataIntegrityError(
                "Point evidence requires a discrete representation"
            )
        if not is_active({"metadata": self.metadata}) or (
            self.source_ref is not None
            and not is_active({"metadata": self.source_ref.metadata})
        ):
            raise ValueError("Held or inactive curve or source")
        for attr in (
            "valid_T_min",
            "valid_T_max",
            "recommended_T_min",
            "recommended_T_max",
            "extrapolation_T_min",
            "extrapolation_T_max",
            "reference_temperature",
        ):
            val = getattr(self, attr)
            if val is not None or attr.startswith("valid_"):
                object.__setattr__(self, attr, number(val, attr, minimum=0))
        lo, hi = self.valid_T_min, self.valid_T_max
        if hi < lo:
            raise ValueError("Reversed validity interval")
        rmin, rmax = self.recommended_T_min, self.recommended_T_max
        if (rmin is None) != (rmax is None) or (
            rmin is not None and not lo <= rmin <= rmax <= hi
        ):
            raise ValueError("Recommended interval must be inside validity interval")
        if key == "eps_th" and self.reference_temperature is None:
            raise ValueError("Thermal strain requires a stated reference temperature")

        model = self.model
        while isinstance(model, PiecewiseModel):
            first = model._owners(np.array([lo])).item()
            model = model.branches[first].model
        object.__setattr__(self, "_positive", model.requires_positive_temperature)
        object.__setattr__(self, "model", self.model._bound([(lo, hi)], self._guard))

        if self.dependencies:
            if (
                self.extrapolation_T_min is not None
                or self.extrapolation_T_max is not None
            ):
                raise ValueError("Derived quantities cannot be extrapolated")
            return  # dependency models have already been checked
        _validate_domain(self.model, [(lo, hi)], key, scale)
        if isinstance(self.model, DiscreteModel):
            # Only annotate this curve's bound copy. Printed coordinates retain
            # precision that is lost when a Fahrenheit setpoint repeats in K.
            originals = _validate_evidence(self.model, self.metadata, key, scale)
            object.__setattr__(self.model, "_originals", originals)
        a, b = self.extrapolation_T_min, self.extrapolation_T_max
        if a is not None or b is not None:
            if a is None or b is None or not a <= lo < hi <= b or (a, b) == (lo, hi):
                raise ValueError(
                    "Extrapolation bounds must extend a non-singleton validity interval"
                )
            if isinstance(self.model, (DiscreteModel, PiecewiseModel)):
                raise ValueError("Cannot extrapolate discrete or piecewise data")
            _validate_domain(self.model, [(a, b)], key, scale, extended=True)

    @property
    def temperatures(self) -> tuple[float, ...] | None:
        """Exact support of a discrete series. Continuous curves return None."""
        if isinstance(self.model, DiscreteModel):
            return tuple(self.model.temperatures.tolist())
        return None

    def supports(self, T) -> bool:
        """Whether every supplied absolute temperature is in the native domain."""
        if self._guard is not None:
            self._guard()
        try:
            values, _ = self.model._input(T)
        except MissingTemperature:
            return False
        if not values.size:
            raise ValueError("Supply at least one temperature")
        if isinstance(self.model, DiscreteModel):
            return bool(np.isin(values, self.model.temperatures).all())
        if (
            self.dependencies
            and self.property_key == "eps_th"
            and not self.valid_T_min <= self.reference_temperature <= self.valid_T_max
        ):
            return False
        return bool(((self.valid_T_min <= values) & (values <= self.valid_T_max)).all())

    def _domain(self):
        return (
            self.property_key,
            self.valid_T_min,
            self.valid_T_max,
            self._positive,
        )

    def _prepare(self, T, policy):
        if self._guard is not None:
            self._guard()
        policy = validate_policy(policy)
        outer = (
            (self.extrapolation_T_min, self.extrapolation_T_max)
            if self.extrapolation_T_min is not None
            else ()
        )
        if self.reference_temperature is not None:
            outer = (*outer, self.reference_temperature)
        arr, scalar = self.model._input(T, outer)
        if isinstance(self.model, DiscreteModel):
            # Exact support is checked by the model before gathering any values.
            return arr, arr, scalar
        domains = (self._domain(),) if not self.dependencies else self.model.domains
        extended = None
        if self.extrapolation_T_min is not None:
            extended = (self.extrapolation_T_min, self.extrapolation_T_max)
        return arr, _preflight(arr, policy, domains, extended), scalar

    def _values(self, arr):
        values = self.model._checked_values(arr)
        _check_values(self.property_key, arr, values, self._scale)
        return values

    def _evaluate(self, T, policy, T_ref, units):
        if T_ref is not None and self.property_key != "eps_th":
            raise ValueError("T_ref is only defined for thermal strain")
        target = self.units if units is None else units
        factor = conversion_factor(self.units, target)
        original, adjusted, scalar = self._prepare(T, policy)
        reference = self.reference_temperature
        if T_ref is not None:
            # The source reference can be distinct from every discrete test point.
            ref, ref_scalar = as_array_with_scalar_flag(T_ref)
            if not ref_scalar:
                raise ValueError("T_ref must be scalar")
            ref = preserve_sides(
                T_ref, ref, self.model._boundaries().union({reference})
            )
            reference = float(ref.item())
        try:
            with np.errstate(all="raise"):
                if self.dependencies and self.property_key == "eps_th":
                    values = self.model._strain(adjusted, reference)
                    _check_values("eps_th", adjusted, values, 1.0)
                elif (
                    self.property_key == "eps_th"
                    and reference != self.reference_temperature
                ):
                    if isinstance(self.model, DiscreteModel):
                        raise ValueError("Discrete strain cannot be rebased")
                    ref = np.array([reference])
                    _preflight(ref, "raise", (self._domain(),))
                    at_reference = self._values(ref).item()
                    values = (self._values(adjusted) - at_reference) / (
                        1 + at_reference * self._scale
                    )
                    _check_values("eps_th", adjusted, values, self._scale)
                else:
                    values = self._values(adjusted)
                if factor != 1:
                    with np.errstate(under="raise"):
                        values = values * factor
        except ArithmeticError as exc:
            raise ValueError(f"Cannot represent {self.property_key} result") from exc
        if self._guard is not None:
            self._guard()
        return (
            restore_scalar_if_needed(values, scalar),
            original,
            adjusted,
            scalar,
            reference,
        )

    def __call__(
        self, T, *, policy: str | None = None, units: str | None = None, T_ref=None
    ):
        return self._evaluate(T, policy, T_ref, units)[0]


def _fields(obj, required, optional=()):
    if not isinstance(obj, Mapping) or not set(required) <= obj.keys() <= set(
        required
    ).union(optional):
        raise ValueError(f"Expected model fields {required}, optional {optional}")


def build_model(model_spec: Mapping[str, Any]) -> NumericModel:
    if not isinstance(model_spec, Mapping) or "type" not in model_spec:
        raise ValueError("Model must be a mapping")
    kind = model_spec.get("type")
    if kind == "discrete":
        _fields(model_spec, ("type", "temperatures", "values"))
        return DiscreteModel(model_spec["temperatures"], model_spec["values"])
    if kind == "tabular":
        _fields(model_spec, ("type", "T", "y"), ("interpolation",))
        return TabularModel(
            model_spec["T"], model_spec["y"], model_spec.get("interpolation", "linear")
        )
    if isinstance(kind, str) and kind in _EQUATIONS:
        _fields(model_spec, ("type", "coefficients"))
        return _EQUATIONS[kind](model_spec["coefficients"])
    if kind == "piecewise":
        _fields(model_spec, ("type", "branches"))
        branches = []
        if not isinstance(model_spec["branches"], (list, tuple)):
            raise ValueError("Expected a sequence of branches")
        for spec in model_spec["branches"]:
            _fields(spec, ("condition", "model"))
            _fields(spec["condition"], ("kind",), ("lower", "upper"))
            branches.append(
                PiecewiseBranch(
                    BranchCondition(**spec["condition"]), build_model(spec["model"])
                )
            )
        return PiecewiseModel(tuple(branches))
    raise ValueError(f"Unsupported model type: {kind}")


def _construct(property_key, record, source_ref, guard):
    if (
        not isinstance(record, Mapping)
        or not {"units", "model", "valid_T_min", "valid_T_max"} <= record.keys()
    ):
        raise ValueError("Curve requires units, model and both temperature limits")
    if not is_active(record):
        raise DataIntegrityError("Held or inactive curve")
    if "evidence" in record:
        raise DataIntegrityError("Place point evidence in discrete curve metadata")
    # Flat and nested condition fields are both accepted by the input schema.
    # Preserve every label when the curve becomes a derivation operand.
    metadata = dict(_metadata(record))
    for aliases in _IDENTITY_FIELDS:
        for name in aliases:
            if record.get(name) is not None:
                if metadata.get(name) is not None and record[name] != metadata[name]:
                    raise ValueError(f"Contradictory {name} labels")
                metadata[name] = record[name]
    return PropertyCurve(
        property_key=property_key,
        units=record["units"],
        model=build_model(record["model"]),
        model_type=record["model"]["type"],
        valid_T_min=record["valid_T_min"],
        valid_T_max=record["valid_T_max"],
        recommended_T_min=record.get("recommended_T_min"),
        recommended_T_max=record.get("recommended_T_max"),
        source_ref=source_ref,
        reference_temperature=record.get("reference_temperature"),
        metadata=metadata,
        extrapolation_T_min=record.get("extrapolation_T_min"),
        extrapolation_T_max=record.get("extrapolation_T_max"),
        _guard=guard,
    )


def validate_curve_spec(curve_record, property_key=None) -> None:
    """Run the same model, units and bounds checks as activation."""
    _construct(property_key, curve_record, None, None)


def curve_from_record(
    property_key: str,
    curve_record: Mapping[str, Any],
    source_refs: Mapping[str, SourceRef],
    *,
    guard: Callable[[], None] | None = None,
    _material_metadata: Mapping | None = None,
) -> PropertyCurve:
    if not isinstance(curve_record, Mapping) or not is_active(curve_record):
        raise ValueError(f"Invalid, held or inactive curve for {property_key}")
    sid = curve_record.get("source_id")
    if sid is not None and (not isinstance(sid, str) or sid not in source_refs):
        raise ValueError(f"Unknown curve source ID: {sid}")
    if property_key is None:
        raise ValueError("Supply a known property key")
    metadata = _material_metadata or {}
    source = source_refs.get(sid)
    if sid is not None and not isinstance(source, SourceRef):
        raise ValueError(f"Missing curve source: {sid}")
    if not isinstance(curve_record.get("model"), Mapping) or not curve_record["model"]:
        raise ValueError("Curve requires a model record")
    _validate_identity(metadata, curve_record, source)
    curve_meta = curve_record.get("metadata", {})
    evidence = curve_meta.get("evidence", ())
    parents = source_dependencies(metadata) | source_dependencies(curve_meta)
    if sid is None and (
        parents
        or any(
            row.get("source_id") is not None
            for row in (
                curve_meta,
                *evidence,
                *(r.get("metadata", {}) for r in evidence),
            )
        )
    ):
        raise ValueError("Attributed observations need a direct source")
    required = parents | ({sid} if sid is not None else set())
    if required:
        if not required.issubset(source_refs):
            raise ValueError("Missing curve source or dependency")
        graph = source_graph(source_refs)
        upstream = parents.union(*(graph[key] for key in required))
        for key in required | upstream:
            if not is_active({"metadata": source_refs[key].metadata}):
                raise ValueError(f"Inactive source: {key}")
        if upstream:
            meta = dict(
                curve_record.get("metadata", {}), upstream_source_ids=sorted(upstream)
            )
            curve_record = dict(curve_record, metadata=meta)
    return _construct(property_key, curve_record, source, guard)
