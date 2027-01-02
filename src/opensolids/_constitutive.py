"""Research laws with explicit domains and condition-bound inputs.

The bundled observations are never automatically used to calibrate a law.
Inputs are plain SI except absolute temperature, which also accepts Pint.
"""

from __future__ import annotations

import itertools
import math
from bisect import bisect_left
from dataclasses import asdict, dataclass
from typing import ClassVar

import numpy as np

from ._conditions._coverage import _coverage, bounds, intersect
from ._conditions._custom import _assumptions, _text
from ._conditions._identity import digest
from ._conditions._profile import Profile
from ._numeric import number, real_array, vector
from ._profiles._profile import NoEstimateError
from ._temperature import preserve_sides
from ._version import __version__
from .units import as_array_with_scalar_flag, restore_scalar_if_needed
from .validation import DataIntegrityError


def _positive(v, name):
    val = number(v, name, minimum=0)
    if val == 0:
        raise ValueError(f"{name} must be positive")
    return val


def _grid(values, name):
    grid = tuple(vector(values, name).tolist())
    if grid[0] <= 0 or any(b <= a for a, b in itertools.pairwise(grid)):
        raise ValueError(f"{name} must be positive and strictly increasing")
    return grid


def _range(values, name, *, positive=False):
    lo, hi = vector(values, name, length=2).tolist()
    if hi < lo or (positive and lo <= 0):
        raise ValueError(f"Invalid {name} limits")
    return (lo, hi)


def _require(value, interval, name):
    v = real_array(value, name)
    if not v.size or not np.isfinite(v).all():
        raise ValueError(f"Expected finite {name}")
    if np.any((v < interval[0]) | (v > interval[1])):
        raise NoEstimateError(f"{name} outside calibration {interval}")
    return v


def _finite(result):
    a = np.asarray(result, dtype=float)
    if not np.isfinite(a).all():
        raise ValueError("Nonfinite result in calibrated law")
    return restore_scalar_if_needed(a, a.ndim == 0)


def _bracket(grid, x, method, *, rate=False):
    i = bisect_left(grid, x)
    if i < len(grid) and x == grid[i]:
        return i, i, 0.0
    coord = "strain rate" if rate else "temperature"
    if not i or i == len(grid) or method == "point":
        raise NoEstimateError(
            f"No {coord} support at {x}, available grid {grid} ({method})"
        )
    lo, hi = grid[i - 1 : i + 1]
    if rate:

        def ratio(z):
            q = (z - lo) / lo
            return math.log1p(q) if math.isfinite(q) else math.log(z) - math.log(lo)

        fraction = ratio(x) / ratio(hi)
    else:
        fraction = (x - lo) / (hi - lo)
    return i - 1, i, fraction


def _mix(left, right, f):
    return left if f == 0 else right if f == 1 else (1 - f) * left + f * right


def _temperature(T, grid):
    t, scalar = as_array_with_scalar_flag(T)
    if not scalar:
        raise ValueError("Each history uses one fixed temperature")
    if hasattr(T, "magnitude"):
        t = preserve_sides(T, t, grid)
    return t.item()


def _binding(profile, interpolation, source, assumptions):
    if not isinstance(profile, Profile) or profile.identity.kind in (
        "interface",
        "bonded_pair",
        "composite",
    ):
        raise TypeError("Bind a calibration to one physical condition")
    if interpolation not in ("point", "linear"):
        raise ValueError("Choose point or explicit linear interpolation")
    a = _assumptions(assumptions)
    if not a:
        raise ValueError("State the calibration assumptions and loading conditions")
    return profile.id, profile.revision, _text(source, "calibration source"), a


class _Bound:
    """One versioned condition. Every calibration must declare its own assumptions."""

    __slots__ = ()

    def check_coverage(self, temperature_range):
        """Temperature support only. Every evaluation also checks the nonthermal limits."""
        window = bounds(temperature_range, ())
        return {
            **_coverage(self.domain(), window, [], True),
            "model": self.snapshot(),
            "scope": "temperature only, fixed isothermal history",
        }

    def snapshot(self):
        body = {
            "schema": "opensolids.mechanical-law/1",
            "code_version": __version__,
            "kind": self.kind,
            "condition_id": self.condition_id,
            "revision": self.revision,
            "parameters": self._parameters(),
            "design_allowable": False,
        }
        return {**body, "sha256": digest(body)}


@dataclass(frozen=True, slots=True)
class _Law(_Bound):
    """Values in each coefficient column are stored row-major by T, then rate."""

    condition_id: str
    revision: str
    source: str
    assumptions: tuple[str, ...]
    temperature_K: tuple[float, ...]
    interpolation: str
    grid: tuple[tuple[str, tuple[float, ...]], ...]
    limits: tuple[tuple[str, tuple[float, ...]], ...]
    rate_per_s: tuple[float, ...]
    kind: ClassVar[str]
    properties: ClassVar[tuple[str, ...]]

    def coefficients(self, T, *, rate_per_s=None):
        t = _temperature(T, self.temperature_K)
        i, j, weight = _bracket(self.temperature_K, t, self.interpolation)
        if self.rate_per_s:
            r = _positive(rate_per_s, "rate_per_s")
            a, b, f = _bracket(self.rate_per_s, r, self.interpolation, rate=True)
        elif rate_per_s is not None:
            raise ValueError("This law has no strain rate axis")
        else:
            a = b = 0
            f = 0
        n = len(self.rate_per_s) or 1
        return {
            name: _mix(
                _mix(v[i * n + a], v[i * n + b], f),
                _mix(v[j * n + a], v[j * n + b], f),
                weight,
            )
            for name, v in self.grid
        }

    def domain(self):
        g = self.temperature_K
        return (
            [(g[0], g[-1])] if self.interpolation == "linear" else [(t, t) for t in g]
        )

    def _parameters(self):
        data = {
            "temperature_K": list(self.temperature_K),
            "interpolation": self.interpolation,
            "source": self.source,
            "assumptions": list(self.assumptions),
        }
        n = len(self.rate_per_s)
        if n:
            data["rate_per_s"] = list(self.rate_per_s)
        for name, v in self.grid:
            data[name] = (
                [list(v[i : i + n]) for i in range(0, len(v), n)] if n > 1 else list(v)
            )
        for name, v in self.limits:
            data[name] = v[0] if len(v) == 1 else list(v)
        return data


def _bind(
    cls,
    profile,
    temperature_K,
    interpolation,
    source,
    assumptions,
    inputs,
    limits,
    *,
    rate=(),
):
    binding = _binding(profile, interpolation, source, assumptions)
    temperatures = _grid(temperature_K, "temperature_K")
    shape = (len(temperatures), len(rate)) if len(rate) > 1 else (len(temperatures),)
    grid = []
    for name, value in inputs.items():
        arr = real_array(value, name)
        if arr.shape != shape or not np.isfinite(arr).all():
            raise ValueError(f"{name} requires a finite array of shape {shape}")
        if name in ("b", "c"):
            valid = np.all(arr < 0)
        elif name in ("isotropic_Pa", "kinematic_Pa"):
            valid = np.all(arr >= 0)
        else:
            valid = np.all(arr > 0)
        if not valid:
            raise ValueError(f"Invalid sign of {name}")
        grid.append((name, tuple(arr.ravel().tolist())))
    return cls(
        *binding,
        temperatures,
        interpolation,
        tuple(grid),
        tuple(limits.items()),
        rate,
    )


@dataclass(frozen=True, slots=True)
class PlasticPath:
    """Signed uniaxial history starting from zero stress, backstress and plastic strain."""

    strain: tuple[float, ...]
    stress_Pa: tuple[float, ...]
    plastic_strain: tuple[float, ...]
    equivalent_plastic_strain: tuple[float, ...]
    backstress_Pa: tuple[float, ...]
    yield_radius_Pa: tuple[float, ...]
    condition_id: str
    model_sha256: str


class _Hardening(_Law):
    __slots__ = ()
    kind = "hardening"
    properties = ("hardening", "stress_strain")

    def history(self, T, strain, *, rate_per_s):
        """Small-strain uniaxial return map at one temperature and strain-rate magnitude."""
        c = self.coefficients(T, rate_per_s=rate_per_s)
        lim = dict(self.limits)
        max_strain = lim["strain_limit"][0]
        cumulative_limit = lim["cumulative_limit"][0]
        loading = tuple(vector(strain, "strain").tolist())
        if max(map(abs, loading)) > max_strain:
            raise NoEstimateError("Absolute total strain exceeds calibration")
        E, Y, H, K = (
            c[k] for k in ("modulus_Pa", "yield_Pa", "isotropic_Pa", "kinematic_Pa")
        )
        if not math.isfinite(E + H + K):
            raise ValueError("Unrepresentable hardening stiffness")
        ep = p = back = 0.0
        output = []
        for e in loading:
            trial = E * (e - ep)
            relative = trial - back
            dp = max(0.0, abs(relative) - (Y + H * p)) / (E + H + K)
            p += dp
            if p > cumulative_limit:
                raise NoEstimateError("Cumulative plastic strain exceeds calibration")
            ep += math.copysign(dp, relative)
            back = K * ep
            step = (E * (e - ep), ep, p, back, Y + H * p)
            if not all(map(math.isfinite, step)):
                raise ValueError("Nonfinite hardening state")
            output.append(step)
        return PlasticPath(
            loading,
            *zip(*output, strict=True),
            self.condition_id,
            self.snapshot()["sha256"],
        )


def hardening(
    material,
    *,
    temperature_K,
    rate_per_s,
    modulus_Pa,
    yield_Pa,
    isotropic_Pa,
    kinematic_Pa,
    strain_limit,
    cumulative_limit,
    source,
    assumptions,
    interpolation="point",
):
    """Calibrate a linear uniaxial model. H and K are hardening moduli per plastic strain.

    One coefficient per temperature, or a full (temperature, rate) grid for multiple
    positive rate magnitudes. Linear interpolation uses log rate and absolute K.
    """
    rates = _grid(rate_per_s, "rate_per_s")
    return _bind(
        _Hardening,
        material,
        temperature_K,
        interpolation,
        source,
        assumptions,
        {
            "modulus_Pa": modulus_Pa,
            "yield_Pa": yield_Pa,
            "isotropic_Pa": isotropic_Pa,
            "kinematic_Pa": kinematic_Pa,
        },
        {
            "strain_limit": (_positive(strain_limit, "strain_limit"),),
            "cumulative_limit": (_positive(cumulative_limit, "cumulative_limit"),),
        },
        rate=rates,
    )


class _Fatigue(_Law):
    __slots__ = ()
    properties = ("fatigue",)

    def _curve(self, T, mean_stress_Pa):
        p = self.coefficients(T)
        limits = dict(self.limits)
        m = number(mean_stress_Pa, "mean_stress_Pa")
        _require(m, limits.get("mean_stress_range_Pa", (0.0, 0.0)), "mean_stress_Pa")

        def f(n):
            with np.errstate(invalid="raise", over="raise", under="raise"):
                reversals = 2.0 * n
                stress = (p["strength_Pa"] - m) * np.power(reversals, p["b"])
                if "ductility" not in p:
                    return stress
                return stress / p["modulus_Pa"] + p["ductility"] * np.power(
                    reversals, p["c"]
                )

        return f, limits["cycle_range"]

    def amplitude(self, T, cycles, *, mean_stress_Pa=0.0):
        """Return the alternating stress in Pa for Basquin, dimensionless total strain for strain-life."""
        curve, span = self._curve(T, mean_stress_Pa)
        return _finite(curve(_require(cycles, span, "cycles")))

    def life(self, T, amplitude, *, mean_stress_Pa=0.0):
        """Invert the strictly decreasing curve in cycles only within the calibrated domain."""
        curve, (lo, hi) = self._curve(T, mean_stress_Pa)
        lower, upper = curve(np.asarray(hi)), curve(np.asarray(lo))
        if not 0 < lower < upper or not np.isfinite(upper):
            raise ValueError("Indistinguishable or invalid endpoint amplitudes")
        target = _require(amplitude, (lower, upper), "amplitude")
        a, b = np.full_like(target, lo), np.full_like(target, hi)
        for _ in range(64):
            mid = np.sqrt(a) * np.sqrt(b)
            left = curve(mid) > target
            a = np.where(left, mid, a)
            b = np.where(left, b, mid)
        return _finite(
            np.where(
                target == upper, lo, np.where(target == lower, hi, a + (b - a) / 2)
            )
        )


class _Basquin(_Fatigue):
    __slots__ = ()
    kind = "basquin"


class _StrainLife(_Fatigue):
    __slots__ = ()
    kind = "strain_life"


def _cycles(span):
    lo, hi = _range(span, "cycle_range", positive=True)
    if lo == hi or not math.isfinite(2 * hi):
        raise ValueError("Specify a nonempty range representable as reversals")
    return lo, hi


def basquin(
    material,
    *,
    temperature_K,
    strength_Pa,
    b,
    cycle_range,
    source,
    assumptions,
    interpolation="point",
):
    """Fully reversed stress amplitude σ_a = σ′_f (2 N_f)^b, N_f in cycles."""
    return _bind(
        _Basquin,
        material,
        temperature_K,
        interpolation,
        source,
        assumptions,
        {"strength_Pa": strength_Pa, "b": b},
        {"cycle_range": _cycles(cycle_range)},
    )


def strain_life(
    material,
    *,
    temperature_K,
    strength_Pa,
    b,
    ductility,
    c,
    modulus_Pa,
    cycle_range,
    source,
    assumptions,
    mean_stress_range_Pa=(0.0, 0.0),
    interpolation="point",
):
    """Coffin–Manson–Basquin with Morrow correction on the elastic term only.

    Mean stress defaults to zero and must stay within the explicitly calibrated range.
    """
    mean = _range(mean_stress_range_Pa, "mean_stress_range_Pa")
    law = _bind(
        _StrainLife,
        material,
        temperature_K,
        interpolation,
        source,
        assumptions,
        {
            "strength_Pa": strength_Pa,
            "b": b,
            "ductility": ductility,
            "c": c,
            "modulus_Pa": modulus_Pa,
        },
        {"cycle_range": _cycles(cycle_range), "mean_stress_range_Pa": mean},
    )
    if min(dict(law.grid)["strength_Pa"]) <= mean[1]:
        raise ValueError("Morrow correction requires positive effective strength")
    return law


class _Norton(_Law):
    __slots__ = ()
    kind = "norton"
    properties = ("creep",)

    def rate(self, T, stress_Pa):
        """Steady secondary tensile creep rate per second at constant true stress."""
        p = self.coefficients(T)
        limits = dict(self.limits)
        stress = _require(stress_Pa, limits["stress_range_Pa"], "stress_Pa")
        with np.errstate(invalid="raise", over="raise", under="raise"):
            return _finite(
                p["reference_rate_per_s"]
                * (stress / limits["reference_stress_Pa"][0]) ** p["exponent"]
            )

    def strain(self, T, stress_Pa, time_s):
        """Additional strain from the start of a calibrated steady-stage hold."""
        duration = _require(
            time_s, (0.0, dict(self.limits)["duration_limit_s"][0]), "time_s"
        )
        with np.errstate(over="raise", under="raise"):
            return _finite(duration * self.rate(T, stress_Pa))


def norton(
    material,
    *,
    temperature_K,
    reference_rate_per_s,
    reference_stress_Pa,
    exponent,
    stress_range_Pa,
    duration_limit_s,
    source,
    assumptions,
    interpolation="point",
):
    """Secondary creep at fixed temperature. No transient, rupture or damage prediction."""
    span = _range(stress_range_Pa, "stress_range_Pa", positive=True)
    ref = _positive(reference_stress_Pa, "reference_stress_Pa")
    _require(ref, span, "reference_stress_Pa")
    return _bind(
        _Norton,
        material,
        temperature_K,
        interpolation,
        source,
        assumptions,
        {"reference_rate_per_s": reference_rate_per_s, "exponent": exponent},
        {
            "stress_range_Pa": span,
            "reference_stress_Pa": (ref,),
            "duration_limit_s": (_positive(duration_limit_s, "duration_limit_s"),),
        },
    )


@dataclass(frozen=True, slots=True)
class _Rupture(_Bound):
    condition_id: str
    revision: str
    source: str
    assumptions: tuple[str, ...]
    temperature_K: tuple[float, ...]
    interpolation: str
    stress_Pa: tuple[float, ...]
    time_s: tuple[tuple[float, ...], ...]
    stress_interpolation: str
    kind = "rupture"
    properties = ("rupture",)

    def domain(self):
        g = self.temperature_K
        if self.interpolation == "linear":
            return [(g[0], g[-1])]
        return [(t, t) for t in g]

    def _parameters(self):
        return {
            "temperature_K": list(self.temperature_K),
            "stress_Pa": list(self.stress_Pa),
            "time_s": [list(row) for row in self.time_s],
            "interpolation": self.interpolation,
            "stress_interpolation": self.stress_interpolation,
            "source": self.source,
            "assumptions": list(self.assumptions),
        }

    def life(self, T, stress_Pa):
        """Time in seconds for a constant positive tensile stress at fixed T."""
        i, j, f = _bracket(
            self.temperature_K, _temperature(T, self.temperature_K), self.interpolation
        )
        tau = _require(stress_Pa, (self.stress_Pa[0], self.stress_Pa[-1]), "stress_Pa")
        x = np.asarray(self.stress_Pa)
        b = np.searchsorted(x, tau)
        between = x[b] != tau
        if self.stress_interpolation == "point" and np.any(between):
            raise NoEstimateError(
                "Stress between points of a discrete rupture calibration"
            )
        a = np.where(between, b - 1, b)
        if np.any(between):
            # Ratios avoid loss of significance for closely spaced positive knots.
            with np.errstate(over="ignore"):

                def log_ratio(hi, lo):
                    rel = (hi - lo) / lo
                    return np.where(
                        np.isfinite(rel), np.log1p(rel), np.log(hi) - np.log(lo)
                    )

                w = log_ratio(tau, x[a]) / np.where(between, log_ratio(x[b], x[a]), 1.0)

        def row(index):
            y = np.asarray(self.time_s[index])
            if not np.any(between):
                return y[b]
            with np.errstate(over="raise", under="raise", invalid="raise"):
                v = np.exp((1 - w) * np.log(y[a]) + w * np.log(y[b]))
            return np.where(between, np.clip(v, y[b], y[a]), y[b])

        left = row(i)
        return _finite(left if i == j else _mix(left, row(j), f))


def rupture(
    material,
    *,
    temperature_K,
    stress_Pa,
    time_s,
    source,
    assumptions,
    interpolation="point",
    stress_interpolation="point",
):
    """Bind an explicitly calibrated T by tensile-stress grid of rupture times.

    Optional log-log interpolation in stress precedes optional linear interpolation
    of time in temperature. Neither axis is extended. Runouts are not lifetimes.
    """
    binding = _binding(material, interpolation, source, assumptions)
    g = _grid(temperature_K, "temperature_K")
    x = _grid(stress_Pa, "stress_Pa")
    if stress_interpolation not in ("point", "log-log"):
        raise ValueError("Choose point or explicit log-log stress interpolation")
    y = real_array(time_s, "time_s")
    if y.shape != (len(g), len(x)) or not np.isfinite(y).all() or (y <= 0).any():
        raise ValueError(
            "Supply a finite positive time_s grid with shape (temperatures, stresses)"
        )
    if np.any(y[:, 1:] >= y[:, :-1]):
        raise ValueError("Calibrated rupture life must decrease with increasing stress")
    return _Rupture(
        *binding,
        g,
        interpolation,
        x,
        tuple(map(tuple, y.tolist())),
        stress_interpolation,
    )


@dataclass(frozen=True, slots=True)
class DamageFractions:
    """Research accounting for explicit tensile holds. No safety classification."""

    condition_id: str
    calibration_sha256: str
    temperature_K: float
    amplitude_unit: str
    mean_stress_Pa: float
    cycles: tuple[int, ...]
    amplitude: tuple[float, ...]
    hold_stress_Pa: tuple[float, ...]
    hold_s_per_cycle: tuple[float, ...]
    fatigue_life_cycles: tuple[float, ...]
    rupture_life_s: tuple[float, ...]
    fatigue_by_block: tuple[float, ...]
    creep_by_block: tuple[float, ...]
    fatigue_fraction: float
    creep_fraction: float
    interaction_point: tuple[float, float]
    envelope_ratio: float
    design_allowable: ClassVar[bool] = False

    def as_dict(self):
        return {**asdict(self), "design_allowable": False}


@dataclass(frozen=True, slots=True)
class _Interaction(_Bound):
    condition_id: str
    revision: str
    source: str
    assumptions: tuple[str, ...]
    fatigue: _Fatigue
    rupture: _Rupture
    interaction_point: tuple[float, float]
    hold_range_s: tuple[float, float]
    kind = "creep_fatigue"
    properties = ("creep_fatigue",)

    @property
    def interpolation(self):
        return (
            "linear"
            if self.fatigue.interpolation == self.rupture.interpolation == "linear"
            else "point"
        )

    def domain(self):
        return intersect(self.fatigue.domain(), self.rupture.domain())

    def _parameters(self):
        return {
            "fatigue": self.fatigue.snapshot(),
            "rupture": self.rupture.snapshot(),
            "interaction_point": list(self.interaction_point),
            "hold_range_s": list(self.hold_range_s),
            "source": self.source,
            "assumptions": list(self.assumptions),
        }

    def evaluate(
        self,
        T,
        *,
        cycles,
        amplitude,
        hold_stress_Pa,
        hold_s_per_cycle,
        mean_stress_Pa=0.0,
    ):
        """Evaluate one or more constant tensile hold blocks at a single temperature.

        Scalar inputs broadcast over the block list. The active fatigue law fixes
        amplitude units. The ratio is radial distance relative to the user envelope.
        """
        grid = sorted({v for span in self.domain() for v in span})
        t = _temperature(T, grid)
        n, amp, stress, hold = np.broadcast_arrays(
            _require(cycles, (1, 2**53), "cycles"),
            real_array(amplitude, "amplitude"),
            real_array(hold_stress_Pa, "hold_stress_Pa"),
            _require(hold_s_per_cycle, self.hold_range_s, "hold_s_per_cycle"),
        )
        if n.ndim > 1 or not np.equal(n, np.trunc(n)).all():
            raise ValueError("Supply one-dimensional blocks with integer cycle counts")
        mean = number(mean_stress_Pa, "mean_stress_Pa")
        stress_control = isinstance(self.fatigue, _Basquin)
        if stress_control and np.any(amp != stress):
            raise ValueError(
                "Fully reversed stress control requires a hold at peak tension"
            )
        life = np.asarray(self.fatigue.life(T, amp, mean_stress_Pa=mean))
        tr = np.asarray(self.rupture.life(T, stress))
        with np.errstate(over="raise", under="raise", invalid="raise", divide="raise"):
            fatigue = n / life
            creep = n * (hold / tr)
        df, dc = math.fsum(fatigue.flat), math.fsum(creep.flat)
        p, q = self.interaction_point
        ratio = df + dc * ((1 - p) / q) if df * q >= dc * p else dc + df * ((1 - q) / p)
        if not math.isfinite(ratio):
            raise ValueError("Invalid envelope ratio")
        return DamageFractions(
            self.condition_id,
            self.snapshot()["sha256"],
            t,
            "Pa" if stress_control else "1",
            mean,
            tuple(map(int, n.flat)),
            *(
                tuple(a.ravel().tolist())
                for a in (amp, stress, hold, life, tr, fatigue, creep)
            ),
            df,
            dc,
            self.interaction_point,
            ratio,
        )


def creep_fatigue(
    material, *, fatigue, rupture, interaction_point, hold_range_s, source, assumptions
):
    """Explicit time and cycle fractions for isothermal blocks with tensile holds.

    The interaction point is (fatigue, creep) between (0,1) and (1,0).
    The caller must establish consistency of loading, environment, stress measure,
    hold history and calibration. No default envelope or stress relaxation model.
    """
    binding = _binding(material, "point", source, assumptions)
    if not isinstance(fatigue, _Fatigue) or not isinstance(rupture, _Rupture):
        raise TypeError("Supply a fatigue calibration and a rupture time calibration")
    point = tuple(vector(interaction_point, "interaction_point", length=2).tolist())
    if not all(0 < x < 1 for x in point):
        raise ValueError(
            "Each interaction coordinate must be strictly between zero and one"
        )
    law = _Interaction(
        *binding,
        restore_model(material, fatigue.snapshot()),
        restore_model(material, rupture.snapshot()),
        point,
        _range(hold_range_s, "hold_range_s", positive=True),
    )
    if not law.domain():
        raise ValueError("No shared temperature between the two calibrations")
    return law


@dataclass(frozen=True, slots=True)
class _PublishedRate(_Bound):
    """A rate fit against initial stress in a constant-load test. No time law."""

    condition_id: str
    revision: str
    source: str
    assumptions: tuple[str, ...]
    temperature_K: float
    A_per_s_MPa_to_minus_n: float
    exponent: float
    stress_range_Pa: tuple[float, float]
    row_ids: tuple[str, ...]
    observation_revision: str
    locator: str
    source_sha256: str
    kind = "creep_rate_fit"
    properties = ("creep_rate",)
    interpolation = "point"

    def domain(self):
        return [(self.temperature_K, self.temperature_K)]

    def _parameters(self):
        return {"T": self.temperature_K}

    def snapshot(self):
        body = super(_PublishedRate, self).snapshot()
        body.pop("sha256")
        body["publication"] = {
            **asdict(self),
            "equation": "rate_per_s = A * (initial_stress_Pa / 1e6)**n",
            "stress_measure": "initial engineering",
            "time_law": False,
        }
        # The wire representation must be identical before and after JSON parsing.
        for name in ("assumptions", "stress_range_Pa", "row_ids"):
            body["publication"][name] = list(body["publication"][name])
        return {**body, "sha256": digest(body)}

    def rate(self, initial_stress_Pa):
        """Fitted creep rate in 1/s, restricted to observed initial engineering stresses."""
        s = _require(initial_stress_Pa, self.stress_range_Pa, "initial_stress_Pa")
        with np.errstate(over="raise", under="raise", invalid="raise"):
            return _finite(
                self.A_per_s_MPa_to_minus_n * np.power(s / 1e6, self.exponent)
            )

    def records(self):
        from ._profiles._profile import _evidence_db

        db = _evidence_db()
        return tuple(db.get(uid) for uid in self.row_ids)


def creep_rate_fit(material, T):
    """Select one published, single-temperature secondary-rate fit by exact condition."""
    if not isinstance(material, Profile):
        raise TypeError("Select one physical condition")
    if material.id not in ("obs:degroh07-cucrzr-ar", "obs:degroh07-cucrzr-935"):
        raise NoEstimateError("No reviewed constant-load rate fit for this condition")
    temps = (773.15, 923.15)
    t = _temperature(T, temps)
    if t not in temps:
        raise NoEstimateError(
            "Select a measured creep temperature of 773.15 or 923.15 K"
        )
    rows = sorted(
        (
            r
            for test in material.creep_tests(t)
            for r in test.records()
            if r.property == "steady_creep_rate"
        ),
        key=lambda r: float(r.loading["stress_MPa"]),
    )
    state = material.id.rsplit("-", 1)[-1]
    expected = {
        ("ar", 773.15): 7,
        ("935", 773.15): 4,
        ("ar", 923.15): 3,
        ("935", 923.15): 4,
    }
    if len(rows) != expected[state, t] or any(
        r.held
        or r.source_id != "degroh07"
        or r.condition_id != material.id[4:]
        or r.loading["stress_measure"] != "initial engineering"
        or r.loading["control"] != "constant load"
        or r.unit_SI != "1/s"
        for r in rows
    ):
        raise DataIntegrityError("Unreviewed creep fit inputs")
    params = {
        (
            r.revision,
            r.loading["fit_locator"],
            float(r.loading["A_per_s_MPa_to_minus_n"]),
            float(r.loading["exponent"]),
            tuple(float(v) * 1e6 for v in r.loading["fit_range_MPa"]),
        )
        for r in rows
    }
    if len(params) != 1:
        raise DataIntegrityError("Inconsistent fit parameters")
    revision, loc, a, n, span = params.pop()
    if (
        span != tuple(float(rows[i].loading["stress_MPa"]) * 1e6 for i in (0, -1))
        or a <= 0
        or n <= 0
    ):
        raise DataIntegrityError("Unverified stress limits")
    src = rows[0].source
    return _PublishedRate(
        material.id,
        material.revision,
        src.url,
        (
            "NASA/TM–2007-214663. Constant load in vacuum, original area.",
            "Stress restricted to the observed extrema of Table 10 at this temperature.",
            "Rate fit only. No primary or tertiary stage, rupture prediction or allowable.",
        ),
        t,
        a,
        n,
        span,
        tuple(r.row_id for r in rows),
        revision,
        loc,
        src.sha256,
    )


# This fit belongs to one non-isothermal waveform. It must never satisfy
# _Bound or join another material's isothermal damage or fatigue domains.
@dataclass(frozen=True, slots=True)
class _InPhase:
    condition_id: str
    revision: str
    row_ids: tuple[str, ...]
    observation_revision: str
    source_sha256: str
    temperature_range_K: tuple[float, float]
    frequency_Hz: float
    source: str = "bast95"
    locator: str = "NASA CR-198426, §5.7, Tables 7–8, Figs. 15–17, pp. 26–30"
    cycle_range: tuple[int, int] = (45, 9750)
    plastic_strain_range: tuple[float, float] = (0.0003, 0.005)
    strength_psi: int = 159625
    b: float = -0.0572
    ductility: float = 0.0545
    c: float = -0.5279
    cyclic_strength_psi: int = 219584
    n: float = 0.1089
    kind = "tmf_fit"
    assumptions = (
        "In-phase triangular temperature and strain, 600–1200 °F, 0.0056 Hz only.",
        "Four reported tests. No mean stress, frequency, dwell, phase or temperature adjustment.",
        "Separate regressions. Calculated stress. The report states E = 25 million psi, but the table implies 25.3 million. No fit to total strain.",
    )

    def records(self):
        from ._profiles._profile import _evidence_db

        db = _evidence_db()
        return tuple(db.get(uid) for uid in self.row_ids)

    @property
    def strength_Pa(self):
        return self.strength_psi * 6894.757293168361

    @property
    def cyclic_strength_Pa(self):
        return self.cyclic_strength_psi * 6894.757293168361

    def snapshot(self):
        data = {
            k: list(v) if isinstance(v, tuple) else v for k, v in asdict(self).items()
        }
        body = {
            "schema": "opensolids.mechanical-law/1",
            "code_version": __version__,
            "kind": self.kind,
            "condition_id": self.condition_id,
            "revision": self.revision,
            "parameters": {},
            "design_allowable": False,
            "publication": {
                **data,
                "strength_Pa": self.strength_Pa,
                "cyclic_strength_Pa": self.cyclic_strength_Pa,
                "assumptions": list(self.assumptions),
                "stress_amplitude_Pa": "strength_Pa * (2 * cycles)**b",
                "plastic_strain_amplitude": "ductility * (2 * cycles)**c",
                "cyclic_stress_Pa": "cyclic_strength_Pa * plastic_strain_amplitude**n",
                "isothermal": False,
                "phase_angle_deg": 0,
                "waveform": "triangular",
            },
        }
        return {**body, "sha256": digest(body)}

    def plastic_strain_amplitude(self, cycles):
        """Fitted plastic strain half range as a fraction, for this waveform only."""
        n = _require(cycles, self.cycle_range, "cycles")
        return _finite(self.ductility * np.power(2 * n, self.c))

    def stress_amplitude(self, cycles):
        """Fitted amplitude in Pa, based on the publication's calculated stresses."""
        n = _require(cycles, self.cycle_range, "cycles")
        return _finite(self.strength_Pa * np.power(2 * n, self.b))

    def cyclic_stress(self, plastic_strain_amplitude):
        """Independent cyclic stress–strain regression in Pa, using reported plastic amplitudes."""
        e = _require(
            plastic_strain_amplitude,
            self.plastic_strain_range,
            "plastic_strain_amplitude",
        )
        return _finite(self.cyclic_strength_Pa * np.power(e, self.n))

    def life(self, *, stress_amplitude_Pa=None, plastic_strain_amplitude=None):
        """Invert one regression to cycles. No combined law or residual-based extrapolation."""
        if (stress_amplitude_Pa is None) == (plastic_strain_amplitude is None):
            raise ValueError("Supply exactly one stress or plastic strain amplitude")
        if stress_amplitude_Pa is not None:
            f, amp, scale, exponent = (
                self.stress_amplitude,
                stress_amplitude_Pa,
                self.strength_Pa,
                self.b,
            )
        else:
            f, amp, scale, exponent = (
                self.plastic_strain_amplitude,
                plastic_strain_amplitude,
                self.ductility,
                self.c,
            )
        low, high = self.cycle_range
        left, right = f(high), f(low)
        target = _require(amp, (left, right), "amplitude")
        n = 0.5 * np.power(target / scale, 1 / exponent)
        # Rounding after the strict amplitude test must not move a valid result
        # a few ulps past an inclusive boundary on a subsequent forward call.
        return _finite(
            np.where(
                target == right,
                low,
                np.where(target == left, high, np.clip(n, low, high)),
            )
        )


def tmf_fit(material):
    """Select the published in-phase fit for one IN718 forging and waveform."""
    if not isinstance(material, Profile):
        raise TypeError("Select one physical condition")
    if material.id != "obs:bast95-718-tmf":
        raise NoEstimateError(
            "No reviewed thermomechanical fatigue fit for this condition"
        )
    cases = material.fatigue_tests()
    rows = tuple(case.record() for case in cases)
    if (
        tuple(test.cycles for test in cases) != (45, 140, 750, 9750)
        or len({(r.revision, r.source.sha256) for r in rows}) != 1
        or any(
            r.held
            or r.source_id != "bast95"
            or r.T_K is not None
            or not r.event_observed
            or r.condition_id != material.id[4:]
            or r.life_unit != "cycle"
            or r.loading.get("mode") != "in_phase_thermomechanical_fatigue"
            or r.loading.get("waveform") != "triangular"
            or r.loading.get("phase_angle_deg") != 0
            or tuple(r.loading.get("temperature_range_degF", ())) != (600, 1200)
            or r.loading.get("nominal_loading_frequency_Hz") != "0.0056"
            for r in rows
        )
    ):
        raise DataIntegrityError("Incompatible in-phase fatigue experiments")
    return _InPhase(
        material.id,
        material.revision,
        tuple(r.row_id for r in rows),
        rows[0].revision,
        rows[0].source.sha256,
        cases[0].temperature_range_K,
        0.0056,
    )


@dataclass(frozen=True, slots=True)
class _TensileRate:
    """Three fits on one sheet state at exactly one reported test temperature."""

    condition_id: str
    revision: str
    temperature_K: float | None
    coefficients: tuple[tuple[float, float], ...]
    rates_per_s: tuple[float, ...]
    kind = "tensile_rate_fit"
    source = "ellis12"
    locator = "NASA/TM-2012-217108, pp. 8, 70–72, Eq. 38, Table 11, Fig. 44"
    assumptions = (
        "One sheet state. Nominal tensile strain rate in 1/s. No hardening curve or temperature interpolation.",
        "Room temperature has no numerical assignment. Only the rates covered by the corresponding panel in Fig. 44 are included.",
        "The elongation coefficients are in percent per decade as shown by Fig. 44, not stress units.",
    )

    @property
    def rate_range_per_s(self):
        return self.rates_per_s[0], self.rates_per_s[-1]

    def value(self, key, rate_per_s, *, units=None):
        from ._conditions._ellis_products import RATE_KEYS
        from .units import conversion_factor

        if key == "sigma_y":
            key = "sigma_y_02"
        if not isinstance(key, str) or key not in RATE_KEYS:
            raise ValueError("Choose sigma_y_02, sigma_uts or elongation")
        rate = _require(rate_per_s, self.rate_range_per_s, "tensile strain rate (1/s)")
        b, m = self.coefficients[RATE_KEYS.index(key)]
        source, si = ("%", "1") if key == "elongation" else ("MPa", "Pa")
        return _finite(
            (b + m * np.log10(rate))
            * conversion_factor(source, si if units is None else units)
        )

    def sigma_y_02(self, rate_per_s, *, units=None):
        return self.value("sigma_y_02", rate_per_s, units=units)

    def sigma_uts(self, rate_per_s, *, units=None):
        return self.value("sigma_uts", rate_per_s, units=units)

    def elongation(self, rate_per_s, *, units=None):
        return self.value("elongation", rate_per_s, units=units)

    def snapshot(self):
        from ._conditions._ellis_products import RATE_KEYS, TENSILE, rate_revision

        body = {
            "schema": "opensolids.mechanical-law/1",
            "code_version": __version__,
            "kind": self.kind,
            "condition_id": self.condition_id,
            "revision": self.revision,
            "parameters": {"T": self.temperature_K},
            "design_allowable": False,
            "publication": {
                "source": self.source,
                "locator": self.locator,
                "citation": TENSILE.citation,
                "url": TENSILE.url,
                "rights": TENSILE.rights,
                "rights_url": TENSILE.rights_url,
                "source_sha256": TENSILE.sha256,
                "source_hash_basis": TENSILE.hash_basis,
                "numerical_hash": rate_revision(self.condition_id),
                "temperature_K": self.temperature_K,
                "temperature_label": "RT" if self.temperature_K is None else "400 °C",
                "nominal_rates_per_s": list(self.rates_per_s),
                "rate_range_per_s": list(self.rate_range_per_s),
                "assumptions": list(self.assumptions),
                "equation": "b + m * log10(rate_per_s)",
                "coefficients": {
                    key: {"b": b, "m": m, "unit": "%" if key == "elongation" else "MPa"}
                    for key, (b, m) in zip(RATE_KEYS, self.coefficients, strict=True)
                },
            },
        }
        return {**body, "sha256": digest(body)}


def tensile_rate_fit(material, T):
    """Select Eq. 38 for one sheet. Pass None explicitly for the unlocated RT fit."""
    from ._conditions._ellis_products import RATE_FITS, RATES

    if not isinstance(material, Profile) or material.id not in RATE_FITS:
        raise NoEstimateError("No published tensile strain-rate law on this condition")
    temp = None if T is None else _temperature(T, (673.15,))
    if temp is not None and temp != 673.15:
        raise NoEstimateError("Use 673.15 K or None for reported room temperature")
    return _TensileRate(
        material.id,
        material.revision,
        temp,
        RATE_FITS[material.id][int(temp is not None)],
        RATES if temp is None else RATES[:3],
    )


def restore_model(material, snapshot):
    """Revalidate a JSON calibration, its library version and the selected material revision."""
    if (
        not isinstance(snapshot, dict)
        or snapshot.get("schema") != "opensolids.mechanical-law/1"
    ):
        raise ValueError("Supply a mechanical law snapshot")
    data = dict(snapshot)
    check = data.pop("sha256", None)
    choices = {
        f.__name__: f
        for f in (
            hardening,
            basquin,
            strain_life,
            norton,
            rupture,
            creep_fatigue,
            creep_rate_fit,
            tmf_fit,
            tensile_rate_fit,
        )
    }
    factory = choices.get(data.get("kind"))
    if not factory or digest(data) != check or data.get("code_version") != __version__:
        raise DataIntegrityError("Invalid mechanical law type, version or digest")
    if (
        data.get("condition_id") != material.id
        or data.get("revision") != material.revision
    ):
        raise DataIntegrityError(
            "Mechanical calibration and material revision must match"
        )
    params = dict(data["parameters"])
    if factory is creep_fatigue:
        for key, valid in (
            ("fatigue", ("basquin", "strain_life")),
            ("rupture", ("rupture",)),
        ):
            raw = params.get(key)
            if not isinstance(raw, dict) or raw.get("kind") not in valid:
                raise DataIntegrityError("Incorrect nested calibration")
            params[key] = restore_model(material, raw)
    model = factory(material, **params)
    if model.snapshot()["sha256"] != check:
        raise DataIntegrityError(
            "Mechanical calibration and material revision must match"
        )
    return model
