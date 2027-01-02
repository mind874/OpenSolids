"""Transversely isotropic dynamic stiffness in the specimen coordinate frame."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from ._numeric import readonly, real_array, vector
from ._profiles._profile import NoEstimateError
from .units import conversion_factor

_KEYS = tuple(f"C{ij}_dynamic" for ij in (11, 13, 33, 44, 66))


@dataclass(frozen=True, slots=True)
class DynamicStiffness:
    """Voigt form with engineering shear strains, 11, 22, 33, 23, 31, 12.

    Axis 3 is the axis of symmetry. For Hayward's LPBF specimens it is Z.
    A temperature of None means a reported spectrum without a test setpoint.
    """

    condition_id: str
    revision: str
    temperature_K: float | None
    axis_3: str
    source: str
    units: str
    components: tuple[float, ...]
    dataset_hashes: tuple[str, ...]

    def __post_init__(self):
        conversion_factor("Pa", self.units)
        if (
            len(self.components) != 5
            or not isinstance(self.components, tuple)
            or not isinstance(self.dataset_hashes, tuple)
            or len(self.dataset_hashes) != 5
        ):
            raise ValueError("Supply five bound stiffness components")
        vector(self.components, "components", length=5)
        values = self.matrix
        if not np.isfinite(values).all():
            raise ValueError("Stiffness outside representable range")
        scale = np.abs(values).max()
        # Reject singular, indefinite and numerically unresolved compliance.
        if (
            not scale
            or np.linalg.eigvalsh(values / scale)[0] <= 64 * np.finfo(float).eps
        ):
            raise ValueError(
                "Stiffness must be positive definite and numerically resolvable"
            )

    @property
    def matrix(self):
        """Symmetric 6 by 6 dynamic stiffness, in the requested pressure units."""
        a, b, c, d, e = self.components
        f = a - 2 * e
        return readonly(
            np.array(
                [
                    [a, f, b, 0, 0, 0],
                    [f, a, b, 0, 0, 0],
                    [b, b, c, 0, 0, 0],
                    [0, 0, 0, d, 0, 0],
                    [0, 0, 0, 0, d, 0],
                    [0, 0, 0, 0, 0, e],
                ],
                dtype=float,
            )
        )

    def young(self, direction, *, units=None):
        """Directional dynamic Young's modulus for one or more (..., 3) vectors."""
        axis = real_array(direction, "direction")
        if not axis.size or axis.shape[-1:] != (3,) or not np.isfinite(axis).all():
            raise ValueError("Supply finite directions with last dimension 3")
        sizes = np.abs(axis).max(axis=-1, keepdims=True)
        if np.any(sizes == 0):
            raise ValueError("A zero vector has no direction")
        direction = axis / sizes
        x, y, z = np.moveaxis(
            direction / np.linalg.norm(direction, axis=-1, keepdims=True), -1, 0
        )
        # Normal stress dyad in Voigt notation. The compliance maps its shear
        # entries into engineering shear, so these products appear once.
        b = np.stack((x * x, y * y, z * z, y * z, x * z, x * y), axis=-1)
        scale = np.abs(self.matrix).max()
        s = np.linalg.inv(self.matrix / scale)
        factor = 1.0 if units is None else conversion_factor(self.units, units)
        with np.errstate(over="raise", divide="raise", invalid="raise", under="raise"):
            result = scale / np.einsum("...i,ij,...j->...", b, s, b) * factor
        if not np.isfinite(result).all() or np.any(result <= 0):
            raise ValueError(
                "Directional modulus is outside the supported numeric range"
            )
        return result.item() if result.ndim == 0 else result

    def as_dict(self):
        return {
            **asdict(self),
            "component_keys": _KEYS,
            "matrix": self.matrix.tolist(),
            "voigt_order": ["11", "22", "33", "23", "31", "12"],
            "shear_strain": "engineering",
            "symmetry": "transversely isotropic",
            "basis": "dynamic",
            "uncertainty": "No covariance matrix supplied. Read individual component uncertainties at the source.",
        }


def dynamic_stiffness(profile, T=None, *, units="Pa"):
    """Use exactly five transverse dynamic constants from one material and source."""
    if profile.identity.kind in ("composite", "interface", "bonded_pair"):
        raise NoEstimateError("Dynamic stiffness needs a single material condition")
    values = []
    hashes = []
    groups = set()
    for key in _KEYS:
        if T is None:
            cell = profile.nominal(key, units=units)
            values.append(cell["value"])
            hashes.append(cell["dataset_hash"])
            groups.add((cell["source"], None))
        else:
            reading = profile.estimate(key, T, units=units)
            values.append(reading.value)
            hashes.append(reading.dataset_hash)
            groups.add((reading.source.identifier, reading.temperature_K))
    if len(groups) != 1:
        raise NoEstimateError(
            "All components must refer to the same spectrum or user condition"
        )
    source, temperature = groups.pop()
    return DynamicStiffness(
        profile.id,
        profile.revision,
        temperature,
        profile.identity.build_direction or "material axis 3",
        source,
        units,
        tuple(values),
        tuple(hashes),
    )
