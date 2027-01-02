"""Bar-specific BAM geometry. No pooling and no use of corrected values as rho."""

from dataclasses import replace

from ..validation import DataIntegrityError
from ._publication import Publication

# Rehmer et al., v1.1 of both workbooks (CC BY 4.0). The first six numeric
# columns give T (°C), mass (g), three lengths (mm) and density (g/cm³).
# Keep each original sheet name and the exact value of each retained F cell.
_IN = (24, 100, 200, 300, 400, 500, 600, 650, 700, 750, 800)
_SS = (24, 100, 200, 300, 400, 500, 550, 600, 700, 800)
_THIN = (24, 100, 200, 300, 400, 500, 600, 700, 800, 850, 900)
# As measured at 24 °C, followed by all admitted densities in source order.
_BARS = {
    "IN_C_1": (
        (22.247, 100.07, 8.999, 2.993),
        (8.254, 8.228, 8.193, 8.158, 8.121, 8.082, 8.04, 8.013, 7.985, 7.961, 7.936),
    ),
    "IN_C_2": (
        (22.278, 99.92, 9.003, 3),
        (8.255, 8.228, 8.194, 8.159, 8.122, 8.083, 8.041, 8.014, 7.986, 7.962, 7.937),
    ),
    "IN_C_3": (
        (21.441, 100.01, 8.992, 2.89),
        (8.25, 8.223, 8.189, 8.154, 8.117, 8.078, 8.036, 8.009, 7.981, 7.957, 7.932),
    ),
    "IN_C_4": (
        (21.437, 100.01, 8.993, 2.887),
        (8.256, 8.23, 8.195, 8.16, 8.123, 8.084, 8.042, 8.015, 7.987, 7.963, 7.938),
    ),
    "IN_A_V_1": (
        (22.251, 100, 9.003, 2.999),
        (8.241, 8.219, 8.19, 8.16, 8.131, 8.103, 8.074, 8.06, 8.045, 8.031, 8.017),
    ),
    "IN_A_V_2": (
        (22.236, 100.01, 9.002, 3),
        (8.233, 8.211, 8.181, 8.152, 8.123, 8.095, 8.066, 8.052, 8.037, 8.023, 8.009),
    ),
    "IN_A_D_1": (
        (22.254, 100, 9.004, 3.002),
        (8.233, 8.211, 8.182, 8.152, 8.124, 8.095, 8.066, 8.052, 8.038, 8.023, 8.009),
    ),
    "IN_A_D_2": (
        (22.215, 100, 8.995, 2.998),
        (8.238, 8.216, 8.186, 8.157, 8.128, 8.099, 8.071, 8.056, 8.042, 8.028, 8.014),
    ),
    "IN_A_H_1": (
        (22.21, 100.01, 9, 2.999),
        (8.228, 8.206, 8.176, 8.147, 8.118, 8.09, 8.061, 8.047, 8.032, 8.018, 8.004),
    ),
    "IN_A_H_2": (
        (22.202, 100, 9.001, 3),
        (8.222, 8.2, 8.171, 8.142, 8.113, 8.084, 8.055, 8.041, 8.027, 8.013, 7.998),
    ),
    "St_C_1": (
        (21.553, 100.03, 9.013, 3.004),
        (7.958, 7.929, 7.889, 7.847, 7.803, 7.757, 7.733, 7.709, 7.659, 7.607),
    ),
    "St_C_2": (
        (21.561, 100.03, 9.008, 3.007),
        (7.958, 7.929, 7.889, 7.847, 7.802, 7.756, 7.733, 7.708, 7.659, 7.607),
    ),
    "St_C_3": ((21.541, 100.04, 9.012, 3.003), (7.956,)),
    "St_T_50_v_1": (
        (17.017, 100.29, 8.688, 2.459),
        (7.942, 7.913, 7.874, 7.832, 7.788, 7.742, 7.718, 7.694, 7.644, 7.592),
    ),
    "St_T_50_v_2": (
        (16.932, 100.28, 8.685, 2.448),
        (7.942, 7.913, 7.873, 7.831, 7.787, 7.741, 7.717, 7.693, 7.643, 7.592),
    ),
    "St_T_30_v_1": (
        (9.158, 63.97, 6.006, 3.003),
        (7.937, 7.909, 7.869, 7.827, 7.783, 7.737, 7.689, 7.639, 7.588, 7.561),
    ),
    "St_T_30_v_2": (
        (9.165, 64.01, 6.004, 3.006),
        (7.933, 7.904, 7.865, 7.823, 7.779, 7.733, 7.685, 7.635, 7.584, 7.557, 7.531),
    ),
    "St_T_30_v_3": (
        (9.168, 64, 6.005, 3.005),
        (7.938, 7.91, 7.87, 7.828, 7.784, 7.738, 7.69, 7.64, 7.589, 7.562, 7.535),
    ),
    "St_T_30_d_1": (
        (9.371, 64.02, 6.132, 3.007),
        (7.938, 7.91, 7.87, 7.828, 7.784, 7.738, 7.69, 7.64, 7.589, 7.562, 7.535),
    ),
    "St_T_30_d_2": (
        (9.334, 64, 6.133, 2.995),
        (7.94, 7.911, 7.871, 7.829, 7.785, 7.739, 7.691, 7.642, 7.59, 7.564, 7.537),
    ),
    "St_T_30_d_3": (
        (9.147, 64.01, 6.005, 2.998),
        (7.938, 7.909, 7.869, 7.827, 7.783, 7.737, 7.689, 7.639, 7.588),
    ),
    "St_T_30_h_1": (
        (9.129, 64, 6, 2.995),
        (7.938, 7.909, 7.869, 7.827, 7.783, 7.737, 7.689, 7.64, 7.588, 7.562, 7.535),
    ),
    "St_T_30_h_2": (
        (9.168, 64.01, 6.011, 3.002),
        (7.937, 7.908, 7.868, 7.827, 7.783, 7.737, 7.689, 7.639, 7.588, 7.561, 7.534),
    ),
    "St_T_30_h_3": (
        (9.159, 64, 6.005, 3.003),
        (7.936, 7.907, 7.867, 7.825, 7.781, 7.735, 7.688, 7.638, 7.586, 7.56),
    ),
    "St_W_50_d_1": (
        (8.97, 63.99, 5.895, 2.999),
        (7.929, 7.9, 7.86, 7.818, 7.775, 7.729, 7.705, 7.681, 7.631, 7.58),
    ),
    "St_W_50_h_1": (
        (8.148, 63.79, 5.669, 2.845),
        (7.92, 7.891, 7.851, 7.809, 7.765, 7.72, 7.696, 7.672, 7.622, 7.571),
    ),
}


def _process(sheet):
    # Per group in “process parameters” and “specimen overview”. A bar cut
    # diagonally out of a wall was not printed as a diagonal tower.
    if "_C_" in sheet:
        return {}
    ni = sheet.startswith("IN_")
    wall = "_W_" in sheet
    thin = "_30_" in sheet
    along = sheet.split("_")[-2].lower()
    edge45 = wall or along == "h"
    dwell, layers = (
        {"v": (81, 1877), "d": (81, 1493), "h": (83, 259)}[along]
        if ni
        else {"v": (66, 3820), "d": (66, 3030), "h": (65, 751)}[along]
        if thin
        else (65, 1651)
        if wall
        else (65, 2292)
    )
    return {
        "machine": "SLM 280 HL",
        "atmosphere": "argon (<0.1% O2)",
        "rotation_deg": "90",
        "substrate": "AISI314 (1.4841)",
        "substrate_temperature_degC": "200" if ni else "100",
        "spot_um": "140" if ni else "80",
        "hatch_um": "150" if ni else "120",
        "power_W": "350" if ni else "200" if thin else "275",
        "speed_m_per_s": "0.8" if ni or thin else "0.7",
        "layer_um": "60" if ni else "30" if thin else "50",
        "track_to_edge_deg": "45" if edge45 else "0",
        "interlayer_s": str(dwell),
        "blank_layers": str(layers),
        "process_porosity_pct": "<0.005" if ni else "<0.01",
    }


def supplement(info, rows, parts):
    src = rows[0].source
    sheets = {r.specimen_id for r in rows}
    if len(sheets) != 1:
        raise DataIntegrityError(f"Mixed resonance bars {info.id}")
    (sheet,) = sheets
    metadata = _process(sheet)
    if sheet in ("St_W_50_v_1", "St_W_50_v_2"):
        if parts or not all(r.held for r in rows):
            raise DataIntegrityError(f"Unreviewed wall results {info.id}")
        return replace(info, parameters=tuple(sorted(metadata.items())))
    shape, rho = _BARS[sheet]
    metadata.update(
        zip(
            ("mass_g", "length_mm", "width_mm", "thickness_mm"),
            map(str, shape),
            strict=True,
        )
    )
    nickel = sheet.startswith("IN_")
    ts = (_IN if nickel else _THIN if "_30_" in sheet else _SS)[: len(rho)]
    if {r.T_K for r in rows if not r.held} != {round(t + 273.15, 2) for t in ts}:
        raise DataIntegrityError(f"Check resonance temperatures for {info.id}")
    pub = Publication(
        src.source_id,
        src.title,
        src.url,
        src.sha256,
        src.rights,
        src.rights_url,
        src.doi,
        "Original specimen workbook v1.1",
    )
    if nickel:
        parts.append(
            pub.data(
                info,
                "rho",
                rho[0],
                "g/cm^3",
                sheet + "!F4, mass and size in B4:E4",
                "Mass divided by rectangular bar volume",
                basis="derived",
                specimen_id=sheet,
                ts=(24,),
                tu="degC",
                n=1,
                notes="Initial geometric density of the resonance specimen. The density uncertainty was not reported.",
            )
        )
    elif len([d for d in parts if d.key == "rho" and d.values == (rho[0],)]) != 1:
        raise DataIntegrityError(f"Check initial density for {info.id}")
    if len(ts) > 1:
        parts.append(
            pub.data(
                info,
                "rho_corrected",
                rho[1:],
                "g/cm^3",
                f"{sheet}!F5:F{len(ts) + 3}, temperatures in A and correction inputs in G",
                "Geometric density with literature expansion correction",
                basis="derived_with_external_expansion",
                ts=ts[1:],
                tu="degC",
                n=1,
                specimen_id=sheet,
                notes="Calculated for the resonance experiment using external thermal expansion. No independent high-temperature density or CTE measurement. See Rehmer et al., doi:10.1038/s41597-023-02387-6, pp. 4 and 6.",
            )
        )
    return replace(
        info,
        parameters=tuple(sorted(metadata.items())),
        details=info.details
        + (
            " Hot results withheld because the dimensions repeat at every temperature."
            if sheet == "St_C_3"
            else ""
        ),
        compatibility="One resonance bar. Dimensions at 24 °C. Process porosity bounds apply to the build group only. Hot density uses external expansion and is excluded from rho.",
    )
