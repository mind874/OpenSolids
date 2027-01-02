"""Specimen-level tests, published fits and user-calibrated uniaxial laws.

Calibrations are explicit and tied to a material revision. All calculations use Pa, s, K and dimensionless strain.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass

import numpy as np

from ._constitutive import (
    DamageFractions,
    PlasticPath,
    basquin,
    creep_fatigue,
    creep_rate_fit,
    hardening,
    norton,
    restore_model,
    rupture,
    strain_life,
    tensile_rate_fit,
    tmf_fit,
)
from ._immutable import thaw
from ._numeric import number, real_array
from ._profiles._profile import NoEstimateError, _evidence_db
from ._stiffness import DynamicStiffness, dynamic_stiffness
from .units import restore_scalar_if_needed
from .validation import DataIntegrityError

__all__ = [
    "CreepTest",
    "DamageFractions",
    "DynamicStiffness",
    "FatigueTest",
    "PlasticPath",
    "TrueCurve",
    "basquin",
    "creep_fatigue",
    "creep_rate_fit",
    "creep_tests",
    "dynamic_stiffness",
    "engineering_to_true",
    "fatigue_tests",
    "hardening",
    "norton",
    "plastic_strain",
    "restore_model",
    "rupture",
    "strain_life",
    "stress_strain",
    "tensile_rate_fit",
    "tmf_fit",
]


@dataclass(frozen=True, slots=True)
class TrueCurve:
    """Discrete true strain and signed true stress. No origin, yield point or tail is added."""

    condition_id: str
    specimen_id: str
    loading: str
    temperature_K: float | None
    temperature_label: str
    nominal_rate_per_s: float | None
    strain: tuple[float, ...]
    stress_Pa: tuple[float, ...]
    source_id: str
    row_ids: tuple[str, ...]
    revision: str
    modulus_Pa: float | None = None
    modulus_row: str | None = None
    basis: str = "reported"
    strain_reading_allowance: float | None = None
    stress_reading_allowance_Pa: float | None = None
    notes: str = ""

    @property
    def numerical_hash(self):
        from ._conditions._identity import digest

        return digest(
            [
                self.loading,
                self.temperature_K,
                self.temperature_label,
                self.nominal_rate_per_s,
                self.strain,
                self.stress_Pa,
                self.modulus_Pa,
            ]
        )

    def as_dict(self):
        return {**asdict(self), "numerical_hash": self.numerical_hash}

    def records(self):
        return tuple(_evidence_db().get(uid) for uid in self.row_ids)

    def plastic_strain(self, *, modulus_Pa=None):
        """Subtract elastic strain using a matched slope or a supplied modulus."""
        value = self.modulus_Pa if modulus_Pa is None else modulus_Pa
        if value is None:
            raise NoEstimateError(
                "No matched Young's modulus. Supply an explicit modulus_Pa."
            )
        return plastic_strain(self.strain, self.stress_Pa, modulus_Pa=value)


def _unmasked(*values):
    arrays = np.broadcast_arrays(*(real_array(v, "mechanical input") for v in values))
    if any(not a.size or not np.isfinite(a).all() for a in arrays):
        raise ValueError("Use finite nonempty mechanical inputs")
    return arrays


def _output(x):
    a = np.asarray(x, dtype=float)
    if not np.isfinite(a).all():
        raise ValueError("Numerical overflow")
    return restore_scalar_if_needed(a, a.ndim == 0)


def engineering_to_true(strain, stress_Pa, *, uniform_limit):
    """Uniform uniaxial tension only. Declare the last valid engineering strain before necking."""
    eps, sigma = _unmasked(strain, stress_Pa)
    limit = number(uniform_limit, "uniform_limit", minimum=0)
    if np.any((eps < 0) | (eps > limit) | (sigma < 0)):
        raise ValueError(
            "Use nonnegative uniaxial tension up to the supplied uniform strain limit"
        )
    with np.errstate(over="raise"):
        return _output(np.log1p(eps)), _output(sigma * (1 + eps))


def plastic_strain(true_strain, true_stress_Pa, *, modulus_Pa):
    """Small elastic strain approximation ε_pl = ε_true − σ_true/E, without clipping."""
    eps, sigma, E = _unmasked(true_strain, true_stress_Pa, modulus_Pa)
    if np.any(E <= 0):
        raise ValueError("The elastic slope must be positive")
    with np.errstate(over="raise"):
        return _output(eps - sigma / E)


def _rows(profile, T, specimen_id):
    if specimen_id is not None and (
        not isinstance(specimen_id, str) or not specimen_id.strip()
    ):
        raise ValueError("Specify one nonempty specimen ID")
    db = _evidence_db()
    keys = {
        k: v
        for k, v in (("temperature", T), ("specimen_id", specimen_id))
        if v is not None
    }
    for cid in profile.identity.observations:
        yield from db.find(condition_id=cid, held=False, **keys)


def stress_strain(profile, T=None, *, specimen_id=None):
    """Discrete tensile or compressive landmarks per specimen or labeled plot series."""
    groups = defaultdict(dict)
    traces = defaultdict(list)
    for row in _rows(profile, T, specimen_id):
        if row.source_id == "dlr19-dic" and row.property == "stress_true":
            traces[row.condition_id, row.specimen_id, row.T_K].append(row)
            continue
        if row.source_id not in ("ni-nist-2588", "ni-nist-2681"):
            continue
        key = row.condition_id, row.specimen_id, row.T_K, row.source_id
        if row.property in groups[key]:
            raise DataIntegrityError("Duplicate specimen property")
        groups[key][row.property] = row
    result = []
    for (_, sid, t), trace in sorted(traces.items()):
        # Keep overlapping marks in plot order. Sorting by strain would imply
        # a monotone test path that the experimental observations do not give.
        trace.sort(key=lambda r: r.history["path"])
        first = trace[0]
        if len({r.history["path"] for r in trace}) != len(trace) or not all(
            r.unit_SI == "Pa"
            and r.value_SI > 0
            and r.revision == first.revision
            and float(r.history["mechanical_strain"]) >= 0.00025
            for r in trace
        ):
            raise DataIntegrityError("Inconsistent DLR stress coordinates")
        result.append(
            TrueCurve(
                profile.id,
                sid,
                "tension",
                t,
                first.original["temperature"],
                None,
                tuple(float(r.history["mechanical_strain"]) for r in trace),
                tuple(r.value_SI for r in trace),
                first.source_id,
                tuple(r.row_id for r in trace),
                first.revision,
                basis="digitized",
                strain_reading_allowance=first.history["strain_reading_allowance"],
                stress_reading_allowance_Pa=first.history[
                    "stress_reading_allowance_MPa"
                ]
                * 1e6,
                notes=first.notes,
            )
        )
    for (_, sid, t, src), props in sorted(groups.items()):
        tension = src == "ni-nist-2588"
        prefix = "stress_true_" if tension else "stress_compressive_true_"
        indexed = sorted(
            (int(k.removeprefix(prefix)), r)
            for k, r in props.items()
            if k.startswith(prefix)
        )
        if not indexed:
            continue
        grid = tuple(
            i / 100 if tension else float(r.history["true_strain"]) for i, r in indexed
        )
        records = [r for _, r in indexed]
        sign = 1 if tension else -1
        rate = "nominal_rate_per_s" if tension else "nominal_strain_rate_per_s"
        E = props.get("E") if tension else None
        if not (
            len({r.history[rate] for r in records}) == 1
            and all(
                r.unit_SI == "Pa"
                and r.value_SI > 0
                and r.revision == records[0].revision
                for r in records
            )
        ):
            raise DataIntegrityError(
                "Inconsistent stress, strain rate or specimen history"
            )
        if tension and (
            grid != (0.05, 0.1, 0.2) or grid[-1] > props["strain_at_uts_true"].value_SI
        ):
            raise DataIntegrityError(
                "Review tensile landmarks relative to maximum load"
            )
        result.append(
            TrueCurve(
                profile.id,
                sid,
                "tension" if tension else "compression",
                t,
                records[0].original["temperature"],
                float(records[0].history[rate]),
                grid,
                tuple(sign * r.value_SI for r in records),
                src,
                tuple(r.row_id for r in records),
                records[0].revision,
                E.value_SI if E else None,
                E.row_id if E else None,
            )
        )
    return tuple(result)


@dataclass(frozen=True, slots=True)
class FatigueTest:
    """One endpoint or right-censored runout. A runout supplies a lower bound only."""

    condition_id: str
    case_id: str
    specimen_id: str | None
    temperature_K: float | None
    temperature_label: str
    control: str
    endpoint: str
    ratio: float | None
    ratio_kind: str
    stress_amplitude_Pa: float | None
    mean_stress_Pa: float | None
    strain_amplitude: float | None
    count: int
    count_unit: str
    event_observed: bool
    row_id: str
    source_id: str
    revision: str

    @property
    def plastic_strain_amplitude(self):
        v = self.record().loading.get("plastic_strain_amplitude")
        return None if v is None else float(v)

    @property
    def calculated_stress_amplitude_Pa(self):
        """Stress inferred in the source from strain and a nominal modulus."""
        return self.record().loading.get("calculated_stress_amplitude_Pa")

    @property
    def temperature_range_K(self):
        """Extrema of an explicit test waveform. Never an isothermal validity range."""
        raw = self.record().loading.get("temperature_range_K")
        return None if raw is None else tuple(raw)

    @property
    def approximate(self):
        """True if a stress amplitude or count is a chart reading."""
        return self.record().basis == "digitized"

    @property
    def log10_count_reading_allowance(self):
        return self.record().loading.get("log10_count_reading_allowance")

    @property
    def stress_amplitude_reading_allowance_Pa(self):
        raw = self.record().loading.get("stress_amplitude_reading_allowance_MPa")
        return float(raw) * 1e6 if raw is not None else None

    @property
    def hold_per_extreme_s(self):
        """Reported dwell at each of the two extremes, if explicitly available."""
        raw = self.record().loading.get("hold_per_extreme_s")
        return None if raw is None else float(raw)

    @property
    def right_censored(self):
        return not self.event_observed

    @property
    def cycles(self):
        return self.count / 2 if self.count_unit == "reversal" else self.count

    def record(self):
        return _evidence_db().get(self.row_id)

    def as_dict(self):
        return {
            **asdict(self),
            "cycles": self.cycles,
            "plastic_strain_amplitude": self.plastic_strain_amplitude,
            "calculated_stress_amplitude_Pa": self.calculated_stress_amplitude_Pa,
            "temperature_range_K": list(self.temperature_range_K)
            if self.temperature_range_K
            else None,
            "hold_per_extreme_s": self.hold_per_extreme_s,
            "right_censored": self.right_censored,
            "loading": thaw(self.record().loading),
            "approximate": self.approximate,
            "log10_count_reading_allowance": self.log10_count_reading_allowance,
            "stress_amplitude_reading_allowance_Pa": self.stress_amplitude_reading_allowance_Pa,
        }


def fatigue_tests(profile, T=None, *, specimen_id=None):
    """Keep cycles, reversals, termination criteria, load control and runouts separate."""
    points = []
    for r in _rows(profile, T, specimen_id):
        if r.property not in ("fatigue_life_cycles", "fatigue_reversals", "tmf_cycles"):
            continue
        if (
            r.event_observed is None
            or r.life_unit not in ("cycle", "reversal")
            or int(r.value) != r.value
        ):
            raise DataIntegrityError(f"Check fatigue endpoint {r.row_id}")
        load = r.loading
        panel = r.property == "tmf_cycles"
        ratio = None if panel else float(load["ratio"])
        amplitude = mean = strain = None
        if panel:
            if r.T_K is not None or r.life_unit != "cycle":
                raise DataIntegrityError("Unreviewed thermal cycle")
            if (
                r.source_id == "bast95"
                and load["mode"] == "in_phase_thermomechanical_fatigue"
            ):
                strain = float(load["total_strain_amplitude"])
            elif (
                r.source_id != "kringe23"
                or load["mode"] != "panel_thermomechanical_fatigue"
            ):
                raise DataIntegrityError("Unreviewed thermal cycle")
        elif r.source_id in ("ono04-hcf", "ono06-hcf"):
            if (
                load["ratio_kind"] != "stress"
                or ratio != 0.01
                or r.life_unit != "cycle"
            ):
                raise DataIntegrityError("Unexpected forged IN718 loading")
            amplitude = float(load["stress_amplitude_MPa"]) * 1e6
            mean = amplitude * (1 + ratio) / (1 - ratio)
        elif r.source_id == "singh05":
            if load["control"] == "load":
                amplitude = float(load["stress_amplitude_MPa"]) * 1e6
                mean = 0.0
            elif load["control"] == "strain":
                strain = float(load["strain_amplitude_pct"]) / 100
            else:
                raise DataIntegrityError("Unknown CuCrZr control")
        elif load["ratio_kind"] == "stress":
            peak = float(load["max_stress_MPa"]) * 1e6
            amplitude = peak * (1 - ratio) / 2
            mean = peak * (1 + ratio) / 2
        elif load["ratio_kind"] == "strain":
            strain = float(load["strain_range_pct"]) / 200
        else:
            raise DataIntegrityError("Unknown cyclic loading convention")
        points.append(
            FatigueTest(
                profile.id,
                load["case_id"],
                r.specimen_id,
                r.T_K,
                r.original["temperature"],
                load["control"],
                load["endpoint"],
                ratio,
                "unknown"
                if r.source_id == "bast95"
                else "not applicable"
                if panel
                else load["ratio_kind"],
                amplitude,
                mean,
                strain,
                int(r.value),
                r.life_unit,
                r.event_observed,
                r.row_id,
                r.source_id,
                r.revision,
            )
        )
    return tuple(sorted(points, key=lambda r: r.case_id))


@dataclass(frozen=True, slots=True)
class CreepTest:
    """One reported tensile creep or rupture case and its available, unheld properties."""

    condition_id: str
    case_id: str
    specimen_id: str | None
    temperature_K: float
    stress_Pa: float
    source_id: str
    revision: str
    row_ids: tuple[str, ...]
    withheld: tuple[str, ...]

    @property
    def initial_stress_Pa(self):
        """No assumption about initial section or control for a rupture-only table."""
        return None if self.source_id == "bast95" else self.stress_Pa

    def records(self):
        return tuple(_evidence_db().get(uid) for uid in self.row_ids)

    def as_dict(self):
        return {
            **asdict(self),
            "initial_stress_Pa": self.initial_stress_Pa,
            "results": {
                r.property: {
                    "value": r.value_SI,
                    "unit": r.unit_SI,
                    "statistic": r.statistic,
                    "row_id": r.row_id,
                }
                for r in self.records()
            },
            "loading": dict(self.records()[0].loading),
        }

    @property
    def rupture_s(self):
        return next(
            (r.value_SI for r in self.records() if r.property == "creep_rupture_time"),
            None,
        )


def creep_tests(profile, T=None, *, specimen_id=None):
    """Return unheld results by case. Never fill a missing rupture time from another test."""
    cases = defaultdict(list)
    for r in _rows(profile, T, specimen_id):
        if r.method == "tensile_creep":
            cases[r.loading["case_id"]].append(r)
    withheld = defaultdict(list)
    for r in profile.observations(include_held=True):
        if r.method == "tensile_creep" and r.held:
            withheld[r.loading["case_id"]].append(r.property)
    output = []
    for case, group in sorted(cases.items()):
        rows = sorted(group, key=lambda r: r.property)
        meta = {
            (
                r.condition_id,
                r.T_K,
                r.specimen_id,
                r.source_id,
                r.revision,
                r.loading["stress_MPa"],
            )
            for r in rows
        }
        if len(meta) != 1 or len({r.property for r in rows}) != len(rows):
            raise DataIntegrityError(f"Ambiguous creep case {case}")
        r = rows[0]
        output.append(
            CreepTest(
                profile.id,
                case,
                r.specimen_id,
                r.T_K,
                float(r.loading["stress_MPa"]) * 1e6,
                r.source_id,
                r.revision,
                tuple(s.row_id for s in rows),
                tuple(sorted(withheld[case])),
            )
        )
    return tuple(output)
