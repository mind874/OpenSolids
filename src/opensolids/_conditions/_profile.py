"""An immutable condition selection shared by the simple and detailed interfaces."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields, replace
from functools import lru_cache

import numpy as np

from .._numeric import affected
from .._profiles._profile import (
    Estimate,
    NoEstimateError,
    _read,
    _support,
    _within,
)
from .._profiles._profile import Profile as _Operations
from .._profiles._series import DEFAULT_K, UNITS
from .._temperature import preserve_sides
from .._version import __version__
from ..units import as_array_with_scalar_flag
from ..validation import DataIntegrityError
from ._catalog import Entry, catalog, entry, observation_digest
from ._dataset import Dataset, Evidence
from ._identity import Condition


@dataclass(frozen=True, slots=True, repr=False, kw_only=True)
class Reading(Estimate):
    """An estimate, the identity that supplied it and the evidence for its inputs."""

    condition_id: str
    dataset_hash: str
    numerical_hash: str
    source_property_key: str
    kind: str
    assumptions: tuple[str, ...]
    evidence: tuple[Evidence, ...]
    rights: str
    rights_url: str
    doi: str
    citation: str
    source_sha256: str
    source_hash_basis: str
    relative_uncertainty: float | None = None
    relative_uncertainty_kind: str = ""
    lower_95: float | None = None
    lower_95_kind: str = ""
    component_id: str = ""
    component_hash: str = ""

    def __repr__(self):
        return f"{Estimate.__repr__(self)} · {self.condition_id}"


def coordinates(T, series):
    k, scalar = as_array_with_scalar_flag(T)
    if not k.size:
        raise ValueError("Supply at least one temperature")
    if hasattr(T, "magnitude"):
        originals = {
            t: pair
            for s in series
            if s.original_temperatures
            for t, pair in zip(s.temperatures, s.original_temperatures, strict=True)
        }
        anchors = sorted(
            {t for s in series for t in (*s.temperatures, *s.breakpoints_K)}
        )
        k = preserve_sides(T, k, anchors, originals=originals)
    return k, scalar


def restrict(data, interpolation):
    if interpolation == "native":
        return data
    if interpolation != "point":
        raise ValueError(
            "Use interpolation='native' for the documented method or 'point' for tabulated knots only"
        )
    return entry(
        data.identity,
        tuple(
            replace(d, points_only=True) if d.method in ("linear", "secant") else d
            for d in data.datasets
        ),
    )


def _by_source(data, source):
    """Constrain the whole selection, including nominal and raw evidence."""
    c = data.identity
    if source is None or c.sources == (source,):
        return data
    if source not in c.sources:
        raise DataIntegrityError(f"Unregistered source on {c.id}")
    datasets = tuple(d for d in data.datasets if d.source.identifier == source)
    rows = ()
    if c.observations:
        from .._profiles._profile import _evidence_db

        db = _evidence_db()
        rows = tuple(
            row
            for cid in c.observations
            for row in db.find(condition_id=cid)
            if row.source_id == source
        )
    # An observation condition itself must never contain multiple sources.
    linked = tuple(dict.fromkeys(row.condition_id for row in rows))
    if linked and any(
        row.source_id != source for cid in linked for row in db.find(condition_id=cid)
    ):
        raise DataIntegrityError(f"Unseparated observations in {c.id}")
    from ._observations import visible_key

    return entry(
        replace(
            c,
            sources=(source,),
            references=tuple(
                dict.fromkeys(mid for d in datasets for mid in d.material_ids)
            ),
            observations=linked,
            observation_sha256=observation_digest(rows) if rows else "",
            held=sum(row.held for row in rows),
            evidence_properties=tuple(sorted({visible_key(row) for row in rows})),
        ),
        datasets,
    )


@lru_cache(maxsize=1024)
def _bound(ident, interpolation, source=None):
    return restrict(_by_source(catalog()[ident], source), interpolation)


def make(data: Entry, mode="easy", interpolation="native", definition=""):
    c = data.identity
    return Profile(
        c.name,
        c.process,
        c.alloy,
        c.aliases,
        "",
        c.state,
        data.datasets,
        data.revision,
        c,
        mode,
        interpolation,
        definition,
    )


@dataclass(frozen=True, slots=True, repr=False)
class Profile(_Operations):
    """A single condition. Neither a temperature nor a missing key can change it."""

    identity: Condition
    mode: str
    interpolation: str
    _definition: str = ""

    def __post_init__(self):
        c = self.identity
        if self.mode not in ("easy", "engineering"):
            raise ValueError("mode must be 'easy' or 'engineering'")
        if c.id.startswith(("user:", "composite:", "interface:")):
            prefix = "interface" if c.kind == "bonded_pair" else c.kind
            if (
                not c.id.startswith(prefix + ":")
                or self.mode != "engineering"
                or self.interpolation != "native"
            ):
                raise DataIntegrityError("Invalid experimental material identity")
            from ._custom import compile_definition

            spec = compile_definition(json.loads(self._definition))
        else:
            if self._definition:
                raise DataIntegrityError("Bundled selections cannot be modified")
            spec = _bound(c.id, self.interpolation, self.source_filter)
        if (
            self._series != spec.datasets
            or self.revision != spec.revision
            or c != spec.identity
            or (
                self.name,
                self.process,
                self.family,
                self.aliases,
                self.variant_of,
                self.description,
            )
            != (c.name, c.process, c.alloy, c.aliases, "", c.state)
        ):
            raise DataIntegrityError(
                "A selection must match its condition, source and revision"
            )
        for s in self._series:
            s.guard()

    @property
    def id(self):
        return self.identity.id

    @property
    def source_filter(self) -> str | None:
        """Optional restriction within a condition with multiple publications."""
        if (
            not self._definition
            and len(self.identity.sources) == 1
            and len(catalog()[self.id].identity.sources) > 1
        ):
            return self.identity.sources[0]
        return None

    @property
    def condition_id(self):
        return self.identity.id

    @property
    def datasets(self) -> tuple[Dataset, ...]:
        for d in self._series:
            d.guard()
        return self._series

    def __repr__(self):
        keys = (
            ", ".join(self.available_properties()) or "no numerical temperature support"
        )
        return f"<OpenSolids {self.id} · {self.name} · {keys}>"

    def available_properties(self, T=None):
        """Return only properties with a numerical temperature, optionally at T."""
        if T is not None:
            return list(self.at(T))
        return list(self.identity.properties)

    def describe(self):
        """Include processing, support, provenance, unit conventions and evidence."""
        data = _Operations.describe(self)
        del data["ambient_window_K"]
        if self._definition:
            data["definition"] = json.loads(self._definition)
        if self.source_filter:
            data["source_filter"] = self.source_filter
        for d, row in zip(self._series, data["series"], strict=True):
            row["selection_keys"] = list(d.selection_keys)
            if d.lower_95_model:
                row["lower_95_model"] = d.lower_95_model
            if not d.temperatures:
                row["support"] = "nominal only, no temperature"
                row["room"] = False
        data.update(
            condition_id=self.id,
            identity=self.identity.as_dict(),
            mode=self.mode,
            interpolation=self.interpolation,
            version=__version__,
            design_allowable=False,
        )
        return data

    def _for(self, key, source=None):
        if not isinstance(key, str) or key not in UNITS:
            raise ValueError(f"Unknown property {key!r}. See available_properties().")
        if source is not None and (not isinstance(source, str) or not source.strip()):
            raise TypeError("Supply an exact, nonempty source identifier")
        series = tuple(
            d
            for d in self._series
            if key in d.selection_keys
            and (source is None or d.source.identifier == source)
        )
        if not series:
            reason = f" from {source!r}" if source is not None else ""
            if key == "sigma_y_02" and any(
                d.key == "sigma_y" and (source is None or d.source.identifier == source)
                for d in self._series
            ):
                reason += (
                    ". The reported yield definition does not confirm a 0.2% offset"
                )
            if key in self.identity.evidence_properties and self.id.startswith(
                "study:ellis12-84-sheet-"
            ):
                raise NoEstimateError(
                    "These properties require a strain rate. Use tensile_rate_fit(T) at 673.15 K or None for RT."
                )
            if key in self.identity.evidence_properties:
                reason += " available for numerical use. See the source observations and review status"
            raise NoEstimateError(
                f"{self.id} has no {key} dataset{reason}. See available_properties()."
            )
        return series

    def _select(self, key, T, source, *, allow_gaps=False):
        series = tuple(d for d in self._for(key, source) if d.temperatures)
        if not series:
            raise NoEstimateError(
                f"{self.id} reports {key} without a temperature. See nominal({key!r})."
            )
        k, scalar = coordinates(T, series)
        missing = np.ones_like(k, dtype=bool)
        parts = []
        for d in series:
            mask = _within(d, k)
            if mask.any():
                parts.append((d, mask, False))
                missing[mask] = False
        if not allow_gaps and missing.any():
            support = " or ".join(_support(s) for s in series)
            raise NoEstimateError(
                f"{self.id} has no {key} at {affected(k, missing)} K. Supported at {support}."
            )
        return k, scalar, parts

    def _trace(self, s, series_number, temperature, ambient, value, target, key):
        base = _Operations._trace(
            self, s, series_number, temperature, ambient, value, target, key
        )
        evidence = tuple(
            e
            for t in base.basis_K
            if s.evidence
            for e in s.evidence[s.temperatures.index(t)]
        )
        return Reading(
            **{f.name: getattr(base, f.name) for f in fields(Estimate) if f.init},
            condition_id=self.id,
            dataset_hash=s.dataset_hash,
            numerical_hash=s.numerical_hash,
            source_property_key=s.key,
            kind=self.identity.kind,
            assumptions=self.identity.assumptions,
            evidence=evidence,
            rights=s.rights,
            rights_url=s.rights_url,
            doi=s.doi,
            citation=s.citation,
            source_sha256=s.source_sha256,
            source_hash_basis=s.source_hash_basis,
            relative_uncertainty=s.relative_uncertainty,
            relative_uncertainty_kind=s.relative_uncertainty_kind,
            lower_95=s.lower_95(value, temperature, target),
            lower_95_kind=(s.lower_95_model or {}).get("kind", ""),
            component_id=s.component_id,
            component_hash=s.component_hash,
        )

    def statistics(
        self, key, T=DEFAULT_K, *, units=None, confidence=None, assume_iid_normal=False
    ):
        """Describe one setpoint or a nominal result (T=None). A t interval requires a sampling assumption."""
        from statistics import mean, stdev

        from .._numeric import number
        from ..units import conversion_factor

        if not isinstance(assume_iid_normal, bool):
            raise TypeError("Use a boolean to declare the sampling assumption")
        if confidence is not None:
            confidence = number(confidence, "confidence")
            if not 0 < confidence < 1 or not assume_iid_normal:
                raise ValueError(
                    "For a Student t interval use 0 < confidence < 1 and assume_iid_normal=True"
                )
        if T is None:
            nominal = self.nominal(key, units=units)
            record = None
            temperature = None
            evidence = tuple(Evidence(**item) for item in nominal["evidence"])
            target = nominal["units"]
            value = nominal["value"]
            series_hash = nominal["dataset_hash"]
            basis = nominal["basis"]
        else:
            record = self.estimate(key, T, units=units)
            temperature = record.temperature_K
            evidence = record.evidence
            target = record.units
            value = record.value
            series_hash = record.dataset_hash
            basis = record.input_basis
        stats = {
            "value": value,
            "units": target,
            "condition_id": self.id,
            "property": key,
            "temperature_K": temperature,
            "dataset_hash": series_hash,
            "n": None,
            "minimum": None,
            "maximum": None,
            "sample_sd": None,
            "mean": None,
            "uncertainty": None,
            "uncertainty_kind": None,
            "statistic": None,
            "reading_allowance": None,
            "design_allowable": False,
            "distribution": None,
            "confidence_interval": None,
        }
        selection = sorted(
            {e.sampling_restriction for e in evidence if e.sampling_restriction}
        )
        if selection:
            stats["sampling_restrictions"] = selection
            if confidence is not None:
                raise NoEstimateError(
                    "The selected specimens do not represent a random sample. "
                    + " ".join(selection)
                )
        if record is not None and record.lower_95 is not None:
            if confidence is not None:
                raise NoEstimateError(
                    "A published lower regression limit is not a specimen confidence interval"
                )
            stats.update(
                lower_95=record.lower_95,
                lower_95_kind=record.lower_95_kind,
                statistic="published fit",
            )
            return stats
        if record is not None and record.relative_uncertainty is not None:
            if confidence is not None:
                raise NoEstimateError(
                    "A method uncertainty does not supply a specimen confidence interval"
                )
            stats.update(
                uncertainty=abs(value) * record.relative_uncertainty,
                relative_uncertainty=record.relative_uncertainty,
                uncertainty_kind=record.relative_uncertainty_kind,
                statistic="survey curve"
                if record.origin == "survey_model"
                else "published fit",
            )
            return stats
        if record is not None and record.method != "point":
            if confidence is not None:
                raise NoEstimateError(
                    "A confidence interval requires independent specimen readings at the exact setpoint"
                )
            return {**stats, "reason": "no_uncertainty_propagation"}
        scale = conversion_factor(UNITS[key], target)
        if len(evidence) > 1:
            # Validate the actual underlying rows, never treat reported group
            # means or published error bars as a new population of specimens.
            rows = record.records() if record is not None else ()
            values = []
            if len(rows) == len(evidence) and all(
                r.n == 1 and r.value_SI is not None for r in rows
            ):
                values = [r.value_SI * scale for r in rows]
            elif (
                not rows
                and all(
                    not e.row_id
                    and e.n == 1
                    and e.specimen_id
                    and e.basis == "measured"
                    and e.statistic == "individual specimen"
                    and e.original_unit
                    and e.original_value
                    for e in evidence
                )
                and len({e.specimen_id for e in evidence}) == len(evidence)
            ):
                values = [
                    float(e.original_value) * conversion_factor(e.original_unit, target)
                    for e in evidence
                ]
                stats["reported_statistic"] = (
                    "recomputed mean" if "derived" in basis else "published mean"
                )
            if values:
                stats.update(
                    n=len(values),
                    mean=mean(values),
                    minimum=min(values),
                    maximum=max(values),
                    sample_sd=stdev(values),
                    statistic="arithmetic mean of released individual specimens",
                )
            else:
                stats["reason"] = "grouped_source_statistics"
        elif evidence:
            e = evidence[0]
            stats.update(
                n=e.n,
                uncertainty=None
                if e.uncertainty_SI is None
                else e.uncertainty_SI * scale,
                uncertainty_kind=e.uncertainty_kind or None,
                statistic=e.statistic or None,
                reading_allowance=e.reading_allowance or None,
            )
        else:
            stats["reason"] = "no_statistic_reported"
        if confidence is not None:
            from scipy.stats import t

            ids = [e.specimen_id for e in evidence]
            n = stats["n"]
            if (
                stats["sample_sd"] is None
                or not stats["sample_sd"]
                or not all(ids)
                or len(set(ids)) != n
                or self.identity.kind == "composite"
            ):
                raise NoEstimateError(
                    "A t interval needs multiple distinct, identified individual specimens with observed scatter"
                )
            h = float(t.isf((1 - confidence) / 2, n - 1)) * stats["sample_sd"] / n**0.5
            if not np.isfinite(h) or h <= 0:
                raise ValueError("Confidence interval cannot be represented")
            stats.update(
                distribution="independent identically distributed normal observations, assumed by user",
                confidence_interval=[stats["mean"] - h, stats["mean"] + h],
                confidence=confidence,
                interval_method="two-sided Student t interval for the population mean",
                specimen_ids=ids,
            )
        return stats

    def observations(self, property=None, *, include_held=False):
        """Return specimen-level records, including unlocated tests and repeated measurements."""
        from .._profiles._profile import _evidence_db
        from ._observations import visible_key

        if not isinstance(include_held, bool):
            raise TypeError("include_held must be boolean")
        if property is not None and (
            not isinstance(property, str) or not property.strip()
        ):
            raise ValueError("Supply the exact property key")
        if property == "sigma_y_02":
            ids = {
                e.row_id
                for d in self._series
                if property in d.selection_keys
                for g in d.evidence
                for e in g
                if e.row_id
            }
            return tuple(
                r
                for r in self.observations("sigma_y", include_held=include_held)
                if r.row_id in ids
            )
        db = _evidence_db()
        return tuple(
            row
            for cid in self.identity.observations
            for row in db.find(condition_id=cid)
            if (include_held or not row.held)
            and (property is None or visible_key(row) == property)
        )

    def nominal(self, key, *, units=None):
        """Return an unlocated report with its source. It cannot be used at T."""
        for d in self._for(key):
            if d.method == "nominal":
                target = d.units if units is None else units
                value = _read(d, np.array([DEFAULT_K]), True, target).item()
                return {
                    "value": value,
                    "units": target,
                    "temperature_K": None,
                    "condition_id": self.id,
                    "property_key": key,
                    "source_property_key": d.key,
                    "condition_revision": self.revision,
                    "kind": self.identity.kind,
                    "method": "nominal",
                    "source": d.source.identifier,
                    "locator": d.source.locator,
                    "dataset_hash": d.dataset_hash,
                    "source_sha256": d.source_sha256,
                    "source_hash_basis": d.source_hash_basis,
                    "citation": d.citation,
                    "notes": d.source.notes,
                    "basis": list(d.basis),
                    "rights": d.rights,
                    "url": d.source.url,
                    "doi": d.doi,
                    "evidence": [asdict(e) for group in d.evidence for e in group],
                }
        raise NoEstimateError(
            f"{self.id} has no nominal {key}. Supply a supported temperature instead."
        )

    def value(self, key, T=DEFAULT_K, *, units=None, source=None):
        """Evaluate any available key on a scalar or a NumPy array in SI by default."""
        return self._numbers(key, T, units, source)

    def G(self, T=DEFAULT_K, *, units=None, source=None):
        """Shear modulus."""
        return self.value("G", T, units=units, source=source)

    def K(self, T=DEFAULT_K, *, units=None, source=None):
        """Bulk modulus."""
        return self.value("K", T, units=units, source=source)

    def check_coverage(
        self,
        temperature_range,
        properties=None,
        *,
        require_continuous=True,
        allow_proxies=False,
        models=(),
    ):
        """Check exact support and individual analysis requirements over a closed interval."""
        from ._coverage import report

        return report(
            self,
            temperature_range,
            properties,
            require_continuous,
            allow_proxies,
            models,
        )

    def snapshot(self):
        """Return an immutable selection as a JSON-compatible document."""
        from ._snapshots import snapshot

        return snapshot(self)

    def sigma_y_02(self, T=DEFAULT_K, *, units=None, source=None):
        """Tensile proof strength with an explicitly established 0.2% offset."""
        return self.value("sigma_y_02", T, units=units, source=source)

    def compressive_yield(self, T=DEFAULT_K, *, units=None, source=None):
        """Compressive yield strength, positive magnitude."""
        return self.value("compressive_yield", T, units=units, source=source)

    def elongation(self, T=DEFAULT_K, *, units=None, source=None):
        """Elongation at failure, dimensionless by default."""
        return self.value("elongation", T, units=units, source=source)

    def reduction_of_area(self, T=DEFAULT_K, *, units=None, source=None):
        """Reduction of area, dimensionless by default."""
        return self.value("reduction_of_area", T, units=units, source=source)

    def _numbers(self, key, T, units, source):
        from ..units import conversion_factor
        from ._solver import _evaluate, _notice, _series

        data = _series(self, key, source)
        target = UNITS[key] if units is None else units
        factors = tuple(conversion_factor(d.unit, target) for d in data)
        result = _evaluate(data, factors, target, T)
        _notice(self, key, data)
        return result

    def curve(self, key, *, units=None, source=None):
        """Prepare a reusable scalar/array evaluator. It will never switch conditions."""
        from ._solver import Property

        self._for(key, source)
        return Property(self, key, UNITS[key] if units is None else units, source)

    def derivative(self, key, T, *, side=None, units=None, source=None):
        """One-sided at endpoints. Specify a side explicitly at interior knots."""
        return self.curve(key, source=source).derivative(T, side=side, units=units)

    def integral(self, key, lower, upper, *, units=None, source=None):
        """Signed integral with respect to absolute temperature, on one continuous segment."""
        return self.curve(key, source=source).integral(lower, upper, units=units)

    def enthalpy(self, T, *, reference_K, units=None, source=None):
        """Sensible specific enthalpy change from reference_K, in J/kg by default."""
        return self.integral("cp", reference_K, T, units=units, source=source)

    def conductivity_integral(self, lower, upper, *, units=None, source=None):
        """Integral of k dT, in W/m by default."""
        return self.integral("k", lower, upper, units=units, source=source)

    def thermal_strain(
        self, T, *, reference_K=None, convention="reported", units=None, source=None
    ):
        """Read or rebase reported strain, or explicitly integrate instantaneous alpha.

        Use convention='engineering' with alpha per initial length, or
        'logarithmic' with alpha per current length. Both return ΔL/L_ref.
        """
        from ._solver import strain

        return strain(self, T, reference_K, convention, units, source)

    def dynamic_stiffness(self, T=None, *, units="Pa"):
        """Inspect a transverse dynamic fit with symmetry axis 3. Never substitutes static constants."""
        from ..mechanics import dynamic_stiffness

        return dynamic_stiffness(self, T, units=units)

    def stress_strain(self, T=None, *, specimen_id=None):
        """Discrete true stress–strain landmarks, separated by test specimen."""
        from ..mechanics import stress_strain

        return stress_strain(self, T, specimen_id=specimen_id)

    def fatigue_tests(self, T=None, *, specimen_id=None):
        """Specimen lives and runouts. Keep the reported endpoint and load control."""
        from ..mechanics import fatigue_tests

        return fatigue_tests(self, T, specimen_id=specimen_id)

    def published_models(self):
        """Reviewed calibrations for this precise identity. None are applied implicitly."""
        from ._ellis_products import RATE_FITS

        if self.id in RATE_FITS:
            return (self.tensile_rate_fit(None), self.tensile_rate_fit(673.15))
        if self.id == "obs:bast95-718-tmf":
            return (self.tmf_fit(),)
        if self.id in ("obs:degroh07-cucrzr-ar", "obs:degroh07-cucrzr-935"):
            return tuple(self.creep_rate_fit(t) for t in (773.15, 923.15))
        return ()

    def tensile_rate_fit(self, T):
        """Published rate sensitivity. Use None for a nominal room-temperature test."""
        from ..mechanics import tensile_rate_fit

        return tensile_rate_fit(self, T)

    def tmf_fit(self):
        """Select a published, fixed-waveform thermomechanical fatigue fit."""
        from ..mechanics import tmf_fit

        return tmf_fit(self)

    def creep_rate_fit(self, T):
        """Explicitly select a published constant-load creep rate fit, if available."""
        from ..mechanics import creep_rate_fit

        return creep_rate_fit(self, T)

    def creep_tests(self, T=None, *, specimen_id=None):
        """Separate tensile creep cases, retaining load and withheld field names."""
        from ..mechanics import creep_tests

        return creep_tests(self, T, specimen_id=specimen_id)

    def derive(
        self, key, T, *, units=None, isotropic=False, convention=None, side=None
    ):
        """Compute one traceable derived value without changing measured-property coverage."""
        from ._derived import derive

        return derive(self, key, T, units, isotropic, convention, side)

    def contact(
        self,
        T,
        *,
        pressure_Pa=None,
        roughness_m=None,
        roughness_measure=None,
        units=None,
    ):
        """Read the measured interface property. Optionally assert pressure or surface condition."""
        from ._interface import contact

        return contact(
            self,
            T,
            pressure_Pa=pressure_Pa,
            roughness_m=roughness_m,
            roughness_measure=roughness_measure,
            units=units,
        )
