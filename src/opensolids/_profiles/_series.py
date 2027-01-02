"""Whitelisted inputs for estimates. No observation search or provider substitution at evaluation time."""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import re
from collections.abc import Callable, Sequence
from contextvars import ContextVar
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from types import MappingProxyType
from urllib.parse import urlsplit

from .. import observations
from ..api import material
from ..observations._low_temperature import LOW_TEMPERATURE_SHA256
from ..units import CANONICAL_UNITS, UREG, as_array_with_scalar_flag, conversion_factor
from ..validation import DataIntegrityError

# Only a profile with an explicit nominal assumption can use this window.
ROOM = (293.15, 303.15)
DEFAULT_K = 298.15
UNITS = MappingProxyType(
    {
        **CANONICAL_UNITS,
        "alpha_mean": "1/K",
        "alpha_model": "1/K",
        "rho_corrected": "kg/m^3",
        "E_dynamic": "Pa",
        "nu_dynamic": "1",
        "brinell_hardness": "1",
        "rockwell_b": "1",
        "rockwell_c": "1",
        "roughness_Ra": "m",
        "fatigue_cycles": "1",
        "fatigue_strength_2e6_50": "Pa",
        "sigma_y_loss": "1",
        "sigma_uts_loss": "1",
        "hollomon_n": "1",
        "sigma_y_02": "Pa",
        "sigma_y_model": "Pa",
        "stress_at_005": "Pa",
        "uniform_elongation": "1",
        "G": "Pa",
        "K": "Pa",
        "G_dynamic": "Pa",
        "E_unspecified": "Pa",
        "G_unspecified": "Pa",
        "nu_unspecified": "1",
        "K_dynamic": "Pa",
        "M_dynamic": "Pa",
        "porosity": "1",
        "relative_density": "1",
        **{f"C{ij}_dynamic": "Pa" for ij in (11, 13, 33, 44, 66)},
        "elongation": "1",
        "reduction_of_area": "1",
        "J_Ic": "J/m^2",
        "fracture_toughness": "Pa*m^0.5",
        "compressive_yield": "Pa",
        "shear_strength": "Pa",
        "vickers_hardness": "Pa",
        "electrical_conductivity": "S/m",
        "electrical_resistivity": "ohm*m",
        "lorenz_number": "V^2/K^2",
        "emissivity": "1",
        "emissivity_ir": "1",
        "tmf_cycles": "1",
        "latent_heat": "J/kg",
        "enthalpy": "J/kg",
        "joint_k": "W/(m*K)",
        "E_compression": "Pa",
        "joint_E_compression": "Pa",
        "joint_compressive_yield": "Pa",
        "joint_shear": "Pa",
        "joint_uts": "Pa",
        "joint_yield_02": "Pa",
        "joint_elongation": "1",
        "joint_reduction_of_area": "1",
        "contact_conductance": "W/(m^2*K)",
        "contact_resistance": "m^2*K/W",
    }
)
STRENGTH = frozenset(("sigma_y", "sigma_uts"))
# Installation verification uses its own registry, even after a local withdrawal.
_VERIFY_REGISTRY = ContextVar("profile_verification_registry", default=None)


@dataclass(frozen=True, slots=True)
class Source:
    identifier: str
    material: str
    route: str
    condition: str
    url: str
    locator: str
    notes: str
    test_method: str = ""


@dataclass(frozen=True, slots=True)
class Series:
    """One condition or an explicit, fixed group of comparable records per knot."""

    source: Source
    key: str
    unit: str
    temperatures: tuple[float, ...]
    values: tuple[float, ...]
    origin: str
    room: bool = False
    reference_K: float | None = None
    row_ids: tuple[tuple[str, ...], ...] = ()
    material_ids: tuple[str, ...] = ()
    revision: str = ""
    proxy: str = ""
    # Polynomial coefficients are constant-first in K. Handbook formulas specify their own order.
    coefficients: tuple[float, ...] = ()
    input_basis: tuple[str, ...] = ()
    original_temperatures: tuple[tuple[float, str], ...] = ()
    breakpoints_K: tuple[float, ...] = ()

    def __post_init__(self):
        x = self.temperatures
        url = urlsplit(self.source.url)
        local = (
            self.origin in ("user_points", "user_linear")
            and self.source.url == "urn:opensolids:user:" + self.revision
            and bool(self.revision)
        )
        if (
            self.key not in UNITS
            or any(
                not field.strip()
                for field in (
                    self.source.identifier,
                    self.source.material,
                    self.source.route,
                    self.source.condition,
                    self.source.locator,
                    self.source.notes,
                    self.origin,
                )
            )
            or (not local and (url.scheme != "https" or not url.hostname))
            or url.username is not None
            or (self.proxy and not self.proxy.strip())
        ):
            raise DataIntegrityError(
                f"Incomplete profile series {self.source.identifier}"
            )
        if any(
            not isinstance(seq, tuple)
            for seq in (
                x,
                self.values,
                self.row_ids,
                self.material_ids,
                self.coefficients,
                self.original_temperatures,
                self.breakpoints_K,
                self.input_basis,
                *self.row_ids,
            )
        ):
            raise DataIntegrityError("Profile arrays must be immutable")
        if any(isinstance(t, bool) or not math.isfinite(t) or t <= 0 for t in x) or any(
            b <= a for a, b in itertools.pairwise(x)
        ):
            raise DataIntegrityError("Expected increasing finite profile temperatures")
        if self.breakpoints_K and (
            self.origin not in ("equation", "handbook")
            or len(x) != 2
            or any(
                isinstance(b, bool) or not x[0] < b < x[-1] for b in self.breakpoints_K
            )
            or any(a >= b for a, b in itertools.pairwise(self.breakpoints_K))
        ):
            raise DataIntegrityError("Invalid profile branch temperatures")
        if not isinstance(self.room, bool):
            raise DataIntegrityError("Room assumptions must be explicit booleans")
        if self.origin == "handbook":
            from ._handbook import validate

            validate(self)
        elif self.origin == "ellis_fit":
            from .._conditions._ellis import validate as validate_ellis

            validate_ellis(self)
        elif self.origin == "plate_fit":
            from .._conditions._cucrzr import validate_plate

            validate_plate(self)
        elif self.origin == "srm_fit":
            from .._conditions._srm import validate_srm

            validate_srm(self)
        elif self.coefficients:
            if (
                not 2 <= len(self.coefficients) <= 3
                or self.origin != "model"
                or len(x) != 2
                or self.room
                or self.values
                or self.row_ids
                or self.material_ids
                or self.key not in ("k", "cp", "rho")
                or not all(
                    not isinstance(c, bool) and math.isfinite(c)
                    for c in self.coefficients
                )
            ):
                raise DataIntegrityError("Unexpected profile polynomial")
            check = list(x)
            if len(self.coefficients) == 3 and self.coefficients[2]:
                vertex = -self.coefficients[1] / (2 * self.coefficients[2])
                if x[0] < vertex < x[1]:
                    check.append(vertex)
            for t in check:
                y = sum(c * t**power for power, c in enumerate(self.coefficients))
                if not math.isfinite(y) or y <= 0:
                    raise DataIntegrityError("Nonphysical profile polynomial")
        elif self.equation:
            if (
                len(x) != 2
                or len(self.material_ids) != 1
                or self.room
                or self.row_ids
                or self.values
            ):
                raise DataIntegrityError("Unexpected profile equation")
        elif len(self.values) != max(1, len(x)):
            raise DataIntegrityError("Profile coordinates do not align")
        if self.room and x and not any(ROOM[0] <= t <= ROOM[1] for t in x):
            raise DataIntegrityError("No ambient basis for profile estimate")
        if not self.room and not x:
            raise DataIntegrityError("Missing profile support")
        if self.original_temperatures:
            if not all(
                isinstance(pair, tuple) and len(pair) == 2
                for pair in self.original_temperatures
            ) or len(self.original_temperatures) != len(x):
                raise DataIntegrityError("Invalid native temperature coordinates")
            for k, (t, unit) in zip(x, self.original_temperatures, strict=True):
                if as_array_with_scalar_flag(UREG.Quantity(t, unit))[0].item() != k:
                    raise DataIntegrityError(
                        "Native temperature does not match its Kelvin coordinate"
                    )
        if not self.input_basis:
            basis = (
                "published_fit" if self.equation or self.coefficients else self.origin
            )
            object.__setattr__(self, "input_basis", (basis,) * max(1, len(self.values)))
        if len(self.input_basis) != max(1, len(self.values)) or not all(
            isinstance(v, str) and v.strip() for v in self.input_basis
        ):
            raise DataIntegrityError("Invalid input basis")
        counts = tuple(map(len, self.row_ids))
        # One of the three 295 K specimens lacks a yield value. Its UTS
        # is valid, so only that specific series can change group size.
        variable_replicates = (
            self.key == "sigma_uts"
            and self.source.identifier == "lt-tobler"
            and self.temperatures == (4, 76, 295)
            and self.origin == "observation_mean"
            and counts == (2, 2, 3)
        )
        reviewed_panel = (
            self.origin == "replicate_points"
            and self.source.identifier
            in (
                "allen12",
                "ns-718-sonntag",
                "ht-avila",
                "aa-adams",
                "cv-aerojet",
                "lt-tobler",
            )
        )
        ids = [uid for group in self.row_ids for uid in group]
        if (
            len(ids) != len(set(ids))
            or any(not re.fullmatch("[a-f0-9]{24}", uid) for uid in ids)
            or len(set(self.material_ids)) != len(self.material_ids)
            or (len(set(counts)) > 1 and not (variable_replicates or reviewed_panel))
        ):
            raise DataIntegrityError("Invalid or overlapping profile inputs")
        if self.row_ids and (
            len(self.row_ids) != len(self.values)
            or any(not group or len(group) != len(set(group)) for group in self.row_ids)
        ):
            raise DataIntegrityError("Missing or duplicate profile evidence")
        if self.key in STRENGTH and reviewed_panel:
            if (
                not x
                or not self.row_ids
                or self.room
                or self.proxy
                or self.material_ids
                or self.source.test_method != "uniaxial_tensile"
            ):
                raise DataIntegrityError("Invalid tensile replicate group")
        elif self.key in STRENGTH and self.origin == "reported_nominal":
            if (
                x
                or not self.room
                or self.proxy
                or self.coefficients
                or not self.source.test_method
            ):
                raise DataIntegrityError(
                    "Unlocated tensile evidence cannot be evaluated at any temperature"
                )
        elif self.key in STRENGTH and self.origin in (
            "observation_points",
            "literature_points",
            "user_points",
        ):
            if (
                self.proxy
                or self.room
                or self.coefficients
                or (
                    self.origin == "observation_points"
                    and (
                        not self.row_ids
                        or self.source.test_method != "uniaxial_tensile"
                    )
                )
            ):
                raise DataIntegrityError("Strength requires explicit test coordinates")
        elif (
            self.key in STRENGTH
            and self.origin != "ellis_fit"
            and (
                self.proxy
                or self.room
                or not self.row_ids
                or not (
                    self.origin == "reference"
                    and self.material_ids
                    or self.revision == LOW_TEMPERATURE_SHA256
                    and not self.material_ids
                    and self.source.test_method == "uniaxial_tensile"
                    and (
                        self.origin == "observation"
                        and self.source.identifier
                        in (
                            "lt-han",
                            "lt-ahmad",
                            "lt-umezawa",
                            "lt-kim",
                            "lt-ono",
                            "lt-ono-2006",
                        )
                        and set(counts) == {1}
                        or self.origin == "observation_mean"
                        and self.source.identifier == "lt-tobler"
                        and self.temperatures == (4, 76, 295)
                        and (
                            variable_replicates
                            or self.key == "sigma_y"
                            and counts == (2, 2, 2)
                        )
                    )
                )
            )
        ):
            raise DataIntegrityError("Strength cannot use proxy or ambient assumptions")
        if (
            self.source.test_method == "secant_to_strain"
            and self.origin == "literature"
        ):
            if (
                (self.source.identifier, self.reference_K)
                not in {
                    ("pintsuk10", 293.15),
                    ("special-metals-625", 294.2611111111111),
                    ("special-metals-718", 294.2611111111111),
                }
                or self.key != "eps_th"
                or self.unit != "micrometer/m"
                or not x
                or x[0] <= self.reference_K <= x[-1]
                or self.room
                or self.row_ids
                or set(self.input_basis) != {"derived"}
            ):
                raise DataIntegrityError("Unexpected secant strain table")
        elif self.source.test_method == "secant_to_strain" and self.origin == "model":
            from .._conditions._cucrzr import _REFERENCE, _THERMAL_T, _TMF_ALPHA, DLR

            if (
                self.key != "eps_th"
                or self.source.identifier != DLR.code
                or self.revision != DLR.sha256
                or self.unit != "micrometer/m"
                or self.reference_K != _REFERENCE
                or x != _THERMAL_T
                or self.room
                or self.row_ids
                or self.material_ids
                or set(self.input_basis) != {"derived"}
                or self.values
                != tuple(
                    a * (t - _REFERENCE)
                    for t, a in zip(_THERMAL_T, _TMF_ALPHA, strict=True)
                )
            ):
                raise DataIntegrityError("Unrecognized DLR panel strain definition")
        elif self.source.test_method == "secant_to_strain" and (
            self.key != "eps_th"
            or self.origin not in ("observation", "observation_mean")
            or self.reference_K is None
            or not x
            or x[0] <= self.reference_K
            or self.room
            or self.unit != "mm/mm"
            or not self.row_ids
            or set(self.input_basis) != {"derived"}
        ):
            raise DataIntegrityError("Invalid strain derived from mean expansion")
        if self.key in ("eps_th", "alpha_mean", "alpha") and not (
            self.key == "alpha"
            and self.reference_K is None
            and (self.material_ids == ("ofhc",) or self.origin.startswith("user_"))
        ):
            if (
                self.reference_K is None
                or isinstance(self.reference_K, bool)
                or not math.isfinite(self.reference_K)
                or self.reference_K <= 0
            ):
                raise DataIntegrityError("Missing expansion reference")
            if self.key == "alpha_mean" and (
                not x or x[0] <= self.reference_K <= x[-1] or self.room
            ):
                raise DataIntegrityError("Invalid mean expansion interval")
        elif self.key == "enthalpy" and self.origin == "srm_fit":
            if self.reference_K != 298:
                raise DataIntegrityError("SRM enthalpy requires a 298 K reference")
        elif self.reference_K is not None:
            raise DataIntegrityError("Unexpected expansion reference")
        factor = conversion_factor(self.unit, UNITS[self.key])
        for y in self.values:
            if (
                isinstance(y, bool)
                or not math.isfinite(y)
                or not math.isfinite(y * factor)
                or (
                    self.key in ("nu", "nu_dynamic", "nu_unspecified")
                    and not -1 < y * factor < 0.5
                )
                or (
                    self.key
                    not in (
                        "nu",
                        "nu_dynamic",
                        "nu_unspecified",
                        "alpha",
                        "alpha_mean",
                        "eps_th",
                        "enthalpy",
                        "C13_dynamic",
                        "porosity",
                        "emissivity",
                        "emissivity_ir",
                        "elongation",
                        "uniform_elongation",
                        "reduction_of_area",
                        "joint_elongation",
                        "joint_reduction_of_area",
                    )
                    and y <= 0
                )
            ):
                raise DataIntegrityError(f"Invalid profile value for {self.key}")
            if (
                self.key
                in (
                    "emissivity",
                    "emissivity_ir",
                    "porosity",
                    "relative_density",
                    "reduction_of_area",
                    "joint_reduction_of_area",
                )
                and not 0 <= y * factor <= 1
            ) or (
                self.key in ("elongation", "uniform_elongation", "joint_elongation")
                and y < 0
            ):
                raise DataIntegrityError(f"Invalid fraction for {self.key}")
        if not self.revision:
            content = json.dumps(
                asdict(self), sort_keys=True, separators=(",", ":"), allow_nan=False
            )
            object.__setattr__(
                self, "revision", hashlib.sha256(content.encode()).hexdigest()
            )
        elif not re.fullmatch("[a-f0-9]{64}", self.revision):
            raise DataIntegrityError("Invalid profile revision")

    @property
    def equation(self):
        return self.origin == "equation"

    @property
    def method(self):
        if self.origin == "handbook":
            return "handbook"
        if self.origin == "ellis_fit":
            if self.key == "k":
                return "ln_polynomial"
            if self.key == "eps_th":
                return "rebased_power"
        if self.coefficients:
            return "polynomial"
        if self.equation:
            return "equation"
        if not self.temperatures:
            return "nominal"
        if (
            self.key in STRENGTH
            or self.origin.endswith("_points")
            or len(self.temperatures) == 1
            or self.source.test_method == "tensile_unload_reload"
        ):
            return "point"
        if self.source.test_method == "secant_to_strain":
            return "secant"
        return "linear"

    def guard(self):
        # Even cached profiles must obey a subsequent provider withdrawal.
        for mid in self.material_ids:
            record = material(mid, registry=_VERIFY_REGISTRY.get())
            if record.data_revision != self.revision:
                raise DataIntegrityError(f"Reference revision changed for {mid}")
            record.curve(self.key)


def celsius(*degrees: float) -> tuple[float, ...]:
    return tuple(as_array_with_scalar_flag(UREG.Quantity(degrees, "degC"))[0].tolist())


def table(
    source: Source,
    key: str,
    unit: str,
    temperatures: tuple[float, ...],
    values: Sequence[float],
    *,
    origin="literature",
    room=False,
    reference_K=None,
) -> Series:
    """Build a legacy table. Its mean expansion entries all follow heating runs."""
    result = Series(
        source, key, unit, temperatures, tuple(values), origin, room, reference_K
    )
    if key == "alpha_mean" and temperatures[0] < reference_K:
        raise DataIntegrityError("Invalid mean expansion interval for heating table")
    return result


def nominal(
    source: Source, key: str, unit: str, value: float, *, origin="typical"
) -> Series:
    """No numerical test coordinate is implied by a supplier or RT label."""
    return table(source, key, unit, (), (value,), origin=origin, room=True)


def proxy(reason: str, *series: Series) -> tuple[Series, ...]:
    if not reason.strip() or any(s.proxy for s in series):
        raise DataIntegrityError("A proxy requires one explicit reason")
    return tuple(replace(s, proxy=reason) for s in series)


def reference(mid: str, key: str, *, room=False, note="") -> Series:
    m = material(mid, registry=_VERIFY_REGISTRY.get())
    c = m.curve(key)
    src = c.source_ref
    metadata = m.metadata
    description = m.condition or m.name
    direction = metadata.get("orientation")
    if direction and direction != "unknown":
        description += f", {direction}"
    # The original title alone can be misleading, e.g. the TRC heading
    # for Inconel 718 has an extra digit in the UNS designation.
    notes = [note or src.title]
    for clarification in (
        src.metadata.get("identity_note"),
        c.metadata.get("edition_note"),
    ):
        if clarification:
            notes[-1] = notes[-1].rstrip(".") + "."
            notes.append(clarification)
    source = Source(
        src.source_id,
        metadata["grade"] if metadata["family"] == "C101" else metadata["family"],
        metadata["route"],
        description,
        src.url_or_citation_id,
        src.page_or_table or src.title,
        " ".join(notes),
        c.metadata.get("method") or c.metadata.get("yield_definition") or "",
    )
    if c.temperatures is None:
        return Series(
            source,
            key,
            c.units,
            (c.valid_T_min, c.valid_T_max),
            (),
            "equation",
            room,
            c.reference_temperature,
            material_ids=(mid,),
            revision=m.data_revision,
            breakpoints_K=tuple(
                sorted(
                    t
                    for t in c.model._boundaries()
                    if c.valid_T_min < t < c.valid_T_max
                )
            ),
        )
    xs = c.temperatures
    result = m.evaluate(key, xs, purpose="reference")
    if len(result.row_ids) != len(xs) or tuple(result.evaluated_temperature_K) != xs:
        raise DataIntegrityError(f"Unaligned source knots for {mid}")
    return Series(
        source,
        key,
        c.units,
        xs,
        tuple(result.value.tolist()),
        "reference",
        room,
        c.reference_temperature,
        tuple((uid,) for uid in result.row_ids),
        (mid,),
        m.data_revision,
        input_basis=(c.metadata["data_origin"],) * len(xs),
    )


def _mean(series: Sequence[Series], label: str, note: str) -> Series:
    """Fixed panel, equal weight at each shared coordinate. Never pool by text search."""
    if not series:
        raise DataIntegrityError("Empty profile panel")
    first = series[0]
    for s in series:
        if (
            (
                s.key,
                s.unit,
                s.temperatures,
                s.original_temperatures,
                s.room,
                s.origin,
                s.source.identifier,
                s.source.route,
                s.source.material,
                s.reference_K,
                s.revision,
                s.input_basis,
                s.source.test_method,
            )
            != (
                first.key,
                first.unit,
                first.temperatures,
                first.original_temperatures,
                first.room,
                first.origin,
                first.source.identifier,
                first.source.route,
                first.source.material,
                first.reference_K,
                first.revision,
                first.input_basis,
                first.source.test_method,
            )
            or s.proxy
            or s.equation
            or not s.row_ids
            or s.key in STRENGTH
        ):
            raise DataIntegrityError("Incompatible profile panel")
    return replace(
        first,
        source=replace(first.source, condition=label, notes=note),
        values=tuple(
            math.fsum(group) / len(series)
            for group in zip(*(s.values for s in series), strict=True)
        ),
        row_ids=tuple(
            tuple(uid for ids in group for uid in ids)
            for group in zip(*(s.row_ids for s in series), strict=True)
        ),
        material_ids=tuple(mid for s in series for mid in s.material_ids),
        origin=first.origin + "_mean" if len(series) > 1 else first.origin,
    )


def panel(ids: tuple[str, ...], label: str, note: str) -> Series:
    return _mean([reference(mid, "k", room=True) for mid in ids], label, note)


@lru_cache(maxsize=8)
def _pack(load: Callable[[], observations.Catalog]):
    return load()


def observed(
    loader: Callable[[], observations.Catalog],
    ids: tuple[str, ...],
    key: str,
    temperatures: tuple[float, ...],
    label: str,
    note: str,
    *,
    room=False,
    rt=False,
) -> Series:
    """Pin condition AND test temperatures. Unavailable or held knots invalidate the selection."""
    catalog = _pack(loader)
    properties = []
    observed_key = {"E_dynamic": "E", "nu_dynamic": "nu"}.get(key, key)
    for cid in ids:
        rows = [
            catalog.get(
                condition_id=cid,
                property=observed_key,
                temperature=t,
            )
            for t in (("RT",) if rt else temperatures)
        ]
        if not rows or any(row.held or row.value_SI is None for row in rows):
            raise DataIntegrityError(f"Held or missing profile input for {cid} / {key}")
        first = rows[0]
        if any(
            (r.source_id, r.unit, r.reference_K, r.method, r.revision)
            != (
                first.source_id,
                first.unit,
                first.reference_K,
                first.method,
                first.revision,
            )
            for r in rows
        ):
            raise DataIntegrityError(f"Mixed profile methods for {cid}")
        dynamic_methods = {"dynamic_flexural", "dynamic_ultrasonic"}
        if (
            key in ("E_dynamic", "nu_dynamic")
            and first.method not in dynamic_methods
            or key == "nu_dynamic"
            and first.method != "dynamic_ultrasonic"
            or key in ("E", "nu")
            and first.method in dynamic_methods
        ):
            raise DataIntegrityError(f"Invalid dynamic modulus source {cid}")
        if rt and (temperatures or not room or first.temperature_kind != "RT"):
            raise DataIntegrityError(f"Invalid ambient profile input {cid}")
        if any(
            row.condition_id != cid
            or row.property != observed_key
            or (not rt and row.T_K != temperatures[i])
            for i, row in enumerate(rows)
        ):
            raise DataIntegrityError(f"Unaligned observation input for {cid}")
        source = Source(
            first.source_id,
            first.condition.material,
            first.condition.route,
            label,
            first.source.url,
            first.source.title,
            note,
            first.method or "",
        )
        properties.append(
            Series(
                source,
                key,
                first.unit,
                temperatures,
                tuple(r.value for r in rows),
                "observation",
                room,
                first.reference_K,
                tuple((r.row_id,) for r in rows),
                revision=first.revision,
                input_basis=tuple(r.basis for r in rows),
            )
        )
    return _mean(properties, label, note)


def tensile_mean(
    loader: Callable[[], observations.Catalog],
    condition: str,
    temperature: float | str,
    *,
    count: int,
    label: str,
    locator: str,
    note: str,
) -> Series:
    """Average a fixed set of distinct specimen IDs for one orientation and test condition."""
    records = _pack(loader).find(
        condition_id=condition, property="E", temperature=temperature
    )
    if len(records) != count or count < 2:
        raise DataIntegrityError(f"Unexpected tensile group size for {condition}")
    first = records[0]
    room = temperature == "RT"
    if len({r.specimen_id for r in records}) != count or any(
        not r.specimen_id
        or r.held
        or r.value_SI is None
        or r.unit != "GPa"
        or r.method != "uniaxial_tensile"
        or r.source_id != first.source_id
        or r.basis != first.basis
        or r.revision != first.revision
        or r.condition_id != condition
        or (r.temperature_kind != "RT" if room else r.T_K != temperature)
        for r in records
    ):
        raise DataIntegrityError(f"Invalid tensile panel for {condition}")
    source = Source(
        first.source_id,
        first.condition.material,
        first.condition.route,
        label,
        "https://doi.org/" + first.source.doi if first.source.doi else first.source.url,
        locator,
        note,
        first.method,
    )
    return Series(
        source,
        "E",
        "GPa",
        () if room else (float(temperature),),
        (math.fsum(r.value for r in records) / count,),
        "observation_mean",
        room=room,
        row_ids=(tuple(sorted(r.row_id for r in records)),),
        revision=first.revision,
        input_basis=(first.basis,),
    )
