"""Small material handles with traceable numbers for preliminary comparisons."""

from __future__ import annotations

import warnings
from dataclasses import asdict, dataclass, field
from functools import lru_cache

import numpy as np

from .. import observations
from .._numeric import affected
from .._temperature import preserve_sides
from .._version import __version__
from ..api import material, point
from ..units import (
    as_array_with_scalar_flag,
    conversion_factor,
    convert_values,
    restore_scalar_if_needed,
)
from ..validation import DataIntegrityError
from . import _handbook
from ._series import DEFAULT_K, ROOM, UNITS, Series, Source

CHART_BASES = frozenset(
    ("digitized", "digitized_derived", "digitized_fit", "chart_estimate")
)


@lru_cache(maxsize=1)
def _evidence_db():
    """Retain one validated immutable observation index for repeated trace reads."""
    return observations.bundled()


class EstimateWarning(UserWarning):
    """A plain number discards a source change, borrowed condition or an assumed temperature."""


class NoEstimateError(ValueError):
    """The selected profile has no basis for this property at this temperature."""


@dataclass(frozen=True, slots=True, repr=False)
class Estimate:
    """One preliminary value with the actual source, coordinate(s) and assumptions."""

    profile: str
    process: str
    family: str
    series_number: int
    property_key: str
    value: float
    units: str
    temperature_K: float
    method: str
    origin: str
    source: Source
    proxy: str
    basis_K: tuple[float, ...]
    input_basis: tuple[str, ...]
    input_values: tuple[float, ...]
    input_unit: str
    reference_K: float | None
    row_ids: tuple[str, ...]
    material_ids: tuple[str, ...]
    revision: str
    profile_revision: str
    purpose: str = field(default="estimate", init=False)
    code_version: str = field(default=__version__, init=False)

    def as_dict(self):
        return asdict(self)

    def records(self) -> tuple:
        """Return contributing reference results or unheld observations in input order.

        Equations and standalone literature tables have no individual catalog rows.
        Use source.locator and source.url for those.
        """
        if not self.row_ids:
            return ()
        if self.material_ids:
            rows = tuple(point(uid, purpose="reference") for uid in self.row_ids)
            if any(
                r.data_revision != self.revision
                or r.material_id not in self.material_ids
                for r in rows
            ):
                raise DataIntegrityError("Profile reference inputs have changed")
        else:
            db = _evidence_db()
            rows = tuple(db.get(uid) for uid in self.row_ids)
            if any(
                r.held
                or r.revision != self.revision
                or r.source_id != self.source.identifier
                for r in rows
            ):
                raise DataIntegrityError("Profile observation inputs have changed")
        return rows

    def __repr__(self):
        flag = (
            "proxy, "
            if self.proxy
            else "model, "
            if self.origin.endswith("model")
            else ""
        )
        if any(b in CHART_BASES for b in self.input_basis):
            flag += "chart estimate, "
        units = "" if self.units == "1" else " " + self.units
        return (
            f"{self.value:.6g}{units} ({flag}{self.method}, "
            f"{self.source.material} · {self.source.route})"
        )


def _support(s: Series) -> str:
    def kelvin(t):
        # Preserve nonterminating conversions such as Fahrenheit test coordinates.
        return str(int(t)) if int(t) == t else repr(float(t))

    parts = []
    if s.method == "point":
        parts.extend(f"{kelvin(t)} K" for t in s.temperatures)
    elif s.temperatures:
        lo, hi = s.temperatures[0], s.temperatures[-1]
        parts.append(f"{kelvin(lo)}–{kelvin(hi)} K")
    if s.room and (
        not s.temperatures
        or s.temperatures[0] > ROOM[0]
        or s.temperatures[-1] < ROOM[1]
    ):
        parts.append(f"ambient {ROOM[0]}–{ROOM[1]} K")
    return ", ".join(parts)


def _within(s: Series, kelvin: np.ndarray) -> np.ndarray:
    if s.method == "nominal":
        return np.zeros_like(kelvin, dtype=bool)
    if s.method == "point":
        return np.isin(kelvin, s.temperatures)
    return (kelvin >= s.temperatures[0]) & (kelvin <= s.temperatures[-1])


def _read(s: Series, kelvin: np.ndarray, ambient: bool, units: str):
    s.guard()
    if s.equation:
        return material(s.material_ids[0]).curve(s.key)(kelvin, units=units)
    if s.method == "handbook":
        native = _handbook.evaluate(s, kelvin)
    elif s.method == "ln_polynomial":
        native = np.polynomial.polynomial.polyval(np.log(kelvin), s.coefficients)
    elif s.method == "rebased_power":
        a, b, n = s.coefficients
        # L(T)/L(reference) - 1, for a percent length-change fit.
        ref = s.reference_K**n
        native = b * (kelvin**n - ref) / (100 + a + b * ref)
        native = np.where(kelvin == s.reference_K, 0.0, native)
    elif s.coefficients:
        native = np.polynomial.polynomial.polyval(kelvin, s.coefficients)
    elif ambient:
        i = s.temperatures.index(_nearest_room_point(s)) if s.temperatures else 0
        native = np.full_like(kelvin, s.values[i])
    elif s.method == "point":
        native = np.asarray(s.values)[np.searchsorted(s.temperatures, kelvin)]
    elif s.method == "secant":
        # Interpolate the interval-mean coefficient, then form strain for this
        # particular interval. Direct interpolation of strain would disagree
        # with alpha_mean(T) between the source temperatures.
        knots = np.asarray(s.temperatures)
        values = np.asarray(s.values)
        secants = values / (knots - s.reference_K)
        native = np.interp(kelvin, knots, secants, left=np.nan, right=np.nan) * (
            kelvin - s.reference_K
        )
        index = np.searchsorted(knots, kelvin)
        native = np.where(knots[index] == kelvin, values[index], native)
    else:
        # Selection has already excluded anything outside the closed source interval.
        native = np.interp(kelvin, s.temperatures, s.values, left=np.nan, right=np.nan)
    return convert_values(native, s.unit, units)


def _nearest_room_point(s: Series) -> float:
    return min(s.temperatures, key=lambda x: abs(x - DEFAULT_K))


def _basis(s: Series, kelvin: float, ambient: bool):
    x = s.temperatures
    if not x:
        return "nominal", (), s.input_basis, s.values, s.row_ids[0] if s.row_ids else ()
    if ambient:
        indices = (x.index(_nearest_room_point(s)),)
        method = "ambient"
    elif s.coefficients or s.equation:
        return s.method, (kelvin,), s.input_basis, (), ()
    else:
        i = int(np.searchsorted(x, kelvin))
        if x[i] == kelvin:
            indices = (i,)
            method = "point"
        else:
            indices = (i - 1, i)
            method = s.method
    return (
        method,
        tuple(x[i] for i in indices),
        tuple(s.input_basis[i] for i in indices),
        tuple(s.values[i] for i in indices),
        tuple(uid for i in indices if s.row_ids for uid in s.row_ids[i]),
    )


def _anchors(series):
    return tuple(
        sorted(
            {
                *ROOM,
                *(t for s in series for t in s.temperatures),
                *(t for s in series for t in s.breakpoints_K),
            }
        )
    )


@dataclass(frozen=True, slots=True, repr=False)
class Profile:
    """A named estimate with ordered sources. Use material() for exact reference conditions."""

    name: str
    process: str
    family: str
    aliases: tuple[str, ...]
    variant_of: str
    description: str
    _series: tuple[Series, ...]
    revision: str

    def __repr__(self):
        return f"<OpenSolids estimate {self.name!r} · {', '.join(self.available_properties())}>"

    def available_properties(self, T=None) -> list[str]:
        """List possible property keys, or only those available at a single temperature."""
        if T is not None:
            return list(self.at(T))
        return list(dict.fromkeys(s.key for s in self._series))

    def describe(self) -> dict:
        """Return the full recipe, native knots, references and interpolation rules."""
        for s in self._series:
            s.guard()
        return {
            "name": self.name,
            "process": self.process,
            "family": self.family,
            "aliases": list(self.aliases),
            "variant_of": self.variant_of,
            "properties": self.available_properties(),
            "purpose": "estimate",
            "description": self.description,
            "revision": self.revision,
            "code_version": __version__,
            "default_K": DEFAULT_K,
            "ambient_window_K": list(ROOM),
            "series": [
                {
                    **asdict(s),
                    "method": s.method,
                    "support": _support(s),
                    "output_unit": UNITS[s.key],
                }
                for s in self._series
            ],
        }

    def _select(self, key, T, source, *, allow_gaps=False):
        if not isinstance(key, str) or key not in UNITS:
            raise ValueError(f"Unknown property {key!r}. See available_properties().")
        series = [s for s in self._series if s.key == key]
        if not series:
            raise NoEstimateError(
                f"{self.name} has no {key} estimate. See available_properties()."
            )
        if source is not None:
            if not isinstance(source, str) or not source.strip():
                raise TypeError("Supply one exact, nonempty source identifier")
            matches = [s for s in series if s.source.identifier == source]
            if len(matches) != 1:
                choices = ", ".join(dict.fromkeys(s.source.identifier for s in series))
                raise NoEstimateError(
                    f"{self.name} needs one {key} dataset for source {source!r}. "
                    f"Available sources are {choices}."
                )
            series = matches
        k, scalar = as_array_with_scalar_flag(T)
        if not k.size:
            raise ValueError("Supply at least one temperature")
        originals = {
            t: pair
            for s in series
            if s.original_temperatures
            for t, pair in zip(s.temperatures, s.original_temperatures, strict=True)
        }
        k = preserve_sides(T, k, _anchors(series), originals=originals)
        missing = np.ones_like(k, dtype=bool)
        parts = []
        # A directly applicable AM series takes precedence over every proxy.
        # Within each tier prefer numeric support to a room assumption.
        for borrowed in (False, True):
            for ambient in (False, True):
                for s in series:
                    if bool(s.proxy) != borrowed or (ambient and not s.room):
                        continue
                    mask = missing & (
                        (k >= ROOM[0]) & (k <= ROOM[1]) if ambient else _within(s, k)
                    )
                    if mask.any():
                        parts.append((s, mask, ambient))
                        missing[mask] = False
                        if not missing.any():
                            return k, scalar, parts
        if allow_gaps:
            return k, scalar, parts
        support = " or ".join(dict.fromkeys(_support(s) for s in series))
        if source is not None:
            support += f" from {source}"
        raise NoEstimateError(
            f"{self.name} has no {key} estimate at {affected(k, missing)} K. "
            f"Available at {support}."
        )

    def estimate(
        self,
        key: str,
        T=DEFAULT_K,
        *,
        units: str | None = None,
        source: str | None = None,
    ) -> Estimate:
        """Explain a value. Supply a source ID to limit the lookup to one dataset.

        A selected source retains its own range and room-temperature rules.
        Unsupported values raise NoEstimateError without trying another source.
        """
        k, scalar, parts = self._select(key, T, source)
        if not scalar:
            raise ValueError("Use one temperature for an estimate trace")
        s, _, ambient = parts[0]
        target = UNITS[key] if units is None else units
        result = _read(s, k, ambient, target)
        return self._trace(
            s, self._series.index(s) + 1, k.item(), ambient, result.item(), target, key
        )

    def sweep(
        self,
        key: str,
        temperatures,
        *,
        units: str | None = None,
        source: str | None = None,
        missing: str = "raise",
    ) -> tuple[Estimate | None, ...]:
        """Trace one property across an ordered, one-dimensional temperature array.

        Each entry is the same trace as estimate() at that coordinate. By default
        the whole request fails at a gap. Set missing="none" to retain a None at
        each unsupported temperature. An unknown key, absent property, invalid
        source, invalid temperature or incompatible unit still raises an error.
        """
        if not isinstance(missing, str) or missing not in ("raise", "none"):
            raise ValueError("missing must be 'raise' or 'none'")
        k, scalar, parts = self._select(
            key, temperatures, source, allow_gaps=missing == "none"
        )
        if scalar or k.ndim != 1:
            raise ValueError("Use a one-dimensional temperature array for a sweep")
        target = UNITS[key] if units is None else units
        # Check even an entirely unsupported sweep before returning gaps.
        conversion_factor(UNITS[key], target)
        traces: list[Estimate | None] = [None] * k.size
        for s, mask, ambient in parts:
            series_number = self._series.index(s) + 1
            values = _read(s, k[mask], ambient, target)
            for i, value in zip(np.flatnonzero(mask), values, strict=True):
                traces[i] = self._trace(
                    s, series_number, float(k[i]), ambient, float(value), target, key
                )
        return tuple(traces)

    def _trace(self, s, series_number, temperature, ambient, value, target, key):
        method, basis, input_basis, inputs, ids = _basis(s, temperature, ambient)
        return Estimate(
            self.name,
            self.process,
            self.family,
            series_number,
            key,
            value,
            target,
            temperature,
            method,
            s.origin,
            s.source,
            s.proxy,
            basis,
            input_basis,
            inputs,
            s.unit,
            s.reference_K,
            ids,
            s.material_ids,
            s.revision,
            self.revision,
        )

    def at(self, T=DEFAULT_K) -> dict[str, Estimate]:
        """Show every supported estimate at one temperature, default 25 °C. Empty outside support."""
        if not as_array_with_scalar_flag(T)[1]:
            raise ValueError("Use one temperature for a profile snapshot")
        results = {}
        for key in self.available_properties():
            try:
                results[key] = self.estimate(key, T)
            except NoEstimateError:
                continue
        return results

    def _numbers(self, key, T, units, source):
        kelvin, scalar, parts = self._select(key, T, source)
        out = np.empty_like(kelvin)
        notes = []
        for s, mask, ambient in parts:
            out[mask] = _read(
                s, kelvin[mask], ambient, UNITS[key] if units is None else units
            )
            if s.proxy:
                notes.append(f"proxy from {s.source.material} ({s.source.route})")
            if ambient:
                notes.append("assumed room-temperature value")
            if (
                any(b in CHART_BASES for b in s.input_basis)
                or s.origin == "chart_estimate"
                or s.source.identifier
                in (
                    "pintsuk10",
                    "lt-ahmad",
                    "lt-weston",
                    "lt-umezawa",
                    "lt-weiss",
                )
            ):
                notes.append("approximate chart readings")
            if s.origin == "plate_fit" and key == "cp":
                notes.append("a cooling fit with R² = 0.14")
            if s.method == "handbook":
                notes.append("a handbook fit at theoretical density")
            if s.origin == "survey_model":
                notes.append("a published survey model without a matched specimen")
            elif s.origin.endswith("model") and not s.proxy:
                notes.append("published simulation inputs")
        if len({s.source.identifier for s, _, _ in parts}) > 1:
            notes.append("source changes within this array")
        if getattr(getattr(self, "identity", None), "kind", "") == "composite":
            notes.append("an experimental composite with explicit assumptions")
        if notes:
            detail = ", ".join(dict.fromkeys(notes))
            warnings.warn(
                f"{self.name} {key} estimate uses {detail}. "
                f"Use .estimate('{key}', T) for the source.",
                EstimateWarning,
                stacklevel=3,
            )
        return restore_scalar_if_needed(out, scalar)

    def k(self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None):
        """Thermal conductivity."""
        return self._numbers("k", T, units, source)

    def cp(self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None):
        """Specific heat capacity."""
        return self._numbers("cp", T, units, source)

    def rho(self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None):
        """Density."""
        return self._numbers("rho", T, units, source)

    def E(self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None):
        """Young's modulus."""
        return self._numbers("E", T, units, source)

    def nu(self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None):
        """Poisson's ratio."""
        return self._numbers("nu", T, units, source)

    def alpha(
        self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None
    ):
        """Instantaneous thermal expansion coefficient."""
        return self._numbers("alpha", T, units, source)

    def alpha_model(
        self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None
    ):
        """Expansion input with no verified tangent or interval convention."""
        return self._numbers("alpha_model", T, units, source)

    def alpha_mean(
        self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None
    ):
        """Mean expansion coefficient from the stated reference."""
        return self._numbers("alpha_mean", T, units, source)

    def eps_th(
        self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None
    ):
        """Thermal strain from the stated reference."""
        return self._numbers("eps_th", T, units, source)

    def diffusivity(
        self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None
    ):
        """Thermal diffusivity."""
        return self._numbers("diffusivity", T, units, source)

    def E_dynamic(
        self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None
    ):
        """Dynamic modulus, method given in the trace."""
        return self._numbers("E_dynamic", T, units, source)

    def nu_dynamic(
        self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None
    ):
        """Dynamic Poisson ratio derived from ultrasonic velocities."""
        return self._numbers("nu_dynamic", T, units, source)

    def sigma_y(
        self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None
    ):
        """Condition-specific yield strength at a reported point."""
        return self._numbers("sigma_y", T, units, source)

    def sigma_uts(
        self, T=DEFAULT_K, *, units: str | None = None, source: str | None = None
    ):
        """Condition-specific ultimate tensile strength at a reported point."""
        return self._numbers("sigma_uts", T, units, source)
