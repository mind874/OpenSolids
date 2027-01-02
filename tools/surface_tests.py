"""Rebuild individual CuCrZr infrared readings and DLR coated panel endpoints."""

from __future__ import annotations

import argparse
import json
from decimal import Context, Decimal, localcontext
from hashlib import sha256
from pathlib import Path

from opensolids.observations._builder import ObservationRows
from opensolids.observations._storage import IntegrityError, canonical

PACK = (
    Path(__file__).resolve().parents[1]
    / "src/opensolids/observations/_surface_tests/surface_tests.json"
)

# Song et al. Fig. 8. Digitized horizontal and vertical bar centres and ends.
# °C, effective emissivity ×1000, vertical half bar ×1000, horizontal half bar K.
# None signifies an obscured bar, not a zero uncertainty. Duplicates are deliberate.
_READINGS = {
    "beam1": (
        (189, 53, 2, None),
        (245, 52, 2, 3.5),
        (250, 56, 3, 4.0),
        (272, 58, 2, 4.0),
        (285, 50, 2, 4.0),
        (285, 48, 2, 4.0),
        (290, 53, 3, 4.5),
        (309, 60, 2, 4.0),
        (318, 50, 2, 4.5),
        (332, 56, 2, 4.5),
        (361, 53, 3, 4.5),
        (367, 58, 3, 6.0),
        (378, 52, 2, 5.0),
        (381, 53, 2, 5.5),
        (383, 60, 2, 6.0),
        (387, 56, 2, 6.0),
        (396, 55, 3, 7.0),
        (399, 63, 2, 6.0),
        (422, 58, 3, 9.5),
        (436, 63, 3, 8.0),
        (440, 54, 3, 10.0),
        (449, 58, 2, 5.5),
        (451, 60, 2, 7.5),
        (470, 64, 3, 10.5),
        (478, 55, 3, 7.5),
        (498, 64, 2, 8.0),
        (502, 67, 2, 8.5),
        (531, 54, 2, 8.5),
        (538, 58, 2, 9.5),
        (542, 57, 3, 9.0),
        (629, 58, 3, 14.0),
        (653, 58, 2, 12.0),
    ),
    "beam2": (
        (116, 71, 3, 2.5),
        (127, 69, 2, 1.5),
        (153, 55, 4, 4.0),
        (156, 56, 3, None),
        (156, 56, 2, 2.0),
        (190, 52, 2, 2.5),
        (203, 44, 2, None),
        (211, 56, 2, 3.5),
        (219, 43, 2, None),
        (237, 52, 2, None),
        (238, 43, 2, 3.0),
        (263, 41, 3, 3.5),
        (266, 56, 2, 3.5),
        (303, 45, 2, None),
        (330, 56, 2, 5.5),
        (343, 45, 2, 4.5),
    ),
    "plate": (
        (147, 73, 3, 2.0),
        (159, 66, 3, 2.0),
        (182, 81, 3, 2.5),
        (203, 71, 2, 2.5),
        (227, 71, 3, 3.0),
        (253, 56, 3, 2.5),
        (286, 45, 3, 4.0),
        (297, 47, 3, 4.0),
    ),
}
_TRACK = "surface-tests"
_CC_BY = "https://creativecommons.org/licenses/by/4.0/"
_DOI = "10.1088/1748-0221/21/07/T07004"
_SONG = "https://iopscience.iop.org/article/" + _DOI + "/pdf"
_IR = (
    "Effective emissivity for a 3–5 µm FLIR X6801sc behind a ZnSe window with assumed transmission 0.68. "
    "Near-surface thermocouples, vacuum around 5 × 10⁻⁵ torr. Transmission measured only to 310 °C. "
    "Do not use as total hemispherical emissivity. The pooled 0.057 ± 0.009 calibration has no lookup. "
    "Temperatures are approximate plotted centres, not nominal setpoints. Multiple readings at one "
    "rounded coordinate remain separate observations. No point interpolation."
)
_HISTORIES = {
    "beam1": "First electron-beam heating",
    "beam2": "Second electron-beam heating after cooling under vacuum",
    "plate": "Hot-plate heating",
}
_TMF_ID = "10.13009/EUCASS2023-922"
_TMF_URL = "https://www.eucass.eu/component/docindexer/?id=7158&task=download"
_TMF = (
    "One DLR M51 thermomechanical fatigue panel per alloy. The 800 ± 3 K surface target "
    "is not a specimen temperature. Coating, geometry, active nitrogen cooling and the laser cycle "
    "are part of each observation. Different coolant flows. The endpoint cannot define a material life curve."
)


def _infrared(b):
    sid = "song26"
    b.tables["sources"].append(
        {
            "source_id": sid,
            "title": "Emissivity measurements of CuCrZr alloy",
            "year": "2026",
            "publisher": "JINST 21 T07004",
            "doi": _DOI,
            "url": _SONG,
            "accessed": "2027-01-01",
            "rights": "CC BY 4.0, Fig. 8 coordinates and bars digitized and converted to SI.",
            "rights_url": _CC_BY,
            "sha256": "71e58a1f9cffe81ae10512af204ca9763fa46c22a75f62825434b68865bc8a79",
            "notes": "Table 1, §§3–4 and Fig. 8. One condition per heating history, samples unassigned.",
            "track": b.track,
        }
    )
    b.credits[sid] = {
        "authors": "J. Song, N. Bultman, M. Reaume, S. I. Eom, W. Franklin, M. Patil, R. Quispe-Abad, E. Wakai and M. Vargas Vallejo",
        "doi": _DOI,
        "version": "2026 JINST 21 T07004",
        "license": "Creative Commons Attribution 4.0",
        "license_url": _CC_BY,
        "changes": "OpenSolids digitized 56 points and visible error bars in Fig. 8. Separated the three heating histories, rounded and converted coordinates.",
    }
    for code, series in _READINGS.items():
        cid = sid + "-cucrzr-" + code
        state = _HISTORIES[code]
        b.condition(
            cid, "CuCrZr", "unspecified", state, "50.8 × 50.8 × 6.35 mm coupon", _IR
        )
        for i, (t, emissivity, dy, dx) in enumerate(series, 1):
            b.add(
                sid,
                cid,
                "emissivity_ir",
                f"{Decimal(emissivity) / 1000:.3f}",
                "1",
                temp=str(t),
                method="infrared_thermocouple",
                statistic="individual camera calibration",
                basis="digitized",
                locator=f"Fig. 8, p. 9, {state}, mark {i} by increasing temperature",
                spread=f"{Decimal(dy) / 1000:.3f}",
                kind="Digitized ± from propagated temperature uncertainty (Eq. 4.2).",
                history={
                    "heating": state,
                    "sample_count_in_campaign": 2 if code == "plate" else 4,
                    "designation": "C18150",
                    "camera": "FLIR X6801sc",
                    "band_um": "3–5",
                    "window": "ZnSe",
                    "window_transmission": "0.68",
                    "temperature_half_bar_K": dx,
                    "reading_allowance": {
                        "emissivity": 0.001,
                        "temperature_K": 0.75,
                        "horizontal_half_bar_K": 0.75 if dx is not None else None,
                    },
                },
                notes="Horizontal uncertainty in history if both ends are visible. Mark numbering is local. Individual specimen identity is unresolved.",
                steps=(
                    "Fig. 8, vector marker and bar coordinates, 0–700 °C and 0.02–0.10 axes. Rounded to 1 °C, 0.001 and 0.5 K for horizontal bar widths.",
                ),
            )


def _panels(b):
    sid = "kringe23"
    b.tables["sources"].append(
        {
            "source_id": sid,
            "title": "Comparison of Experimental Fatigue Life Study for two Inner Liner Materials for Liquid Rocket Engines",
            "year": "2023",
            "publisher": "EUCASS",
            "doi": _TMF_ID,
            "url": _TMF_URL,
            "accessed": "2027-01-01",
            "rights": "© 2023 first author. Numeric endpoint facts only. No open license assumed.",
            "rights_url": _TMF_URL,
            "sha256": "ec2f959da44a616701dd61bfc2c965ae2c3e28e254555acaedf1faf2c2e4fa79",
            "notes": "Table 1, §§2–4, Figs. 10–11 and 14. Laser cycles until cracking in coated panels.",
            "track": b.track,
        }
    )
    b.credits[sid] = {
        "authors": "Pascal H. Kringe, Jörg R. Riccius, Justin Hardi, Michael Oschwald and Stefanie Reese",
        "doi": _TMF_ID,
        "license": "© 2023 first author. EUCASS publication by permission",
        "version": "Aerospace Europe Conference 2023",
        "license_url": _TMF_URL,
        "changes": "OpenSolids recorded two panel endpoints with their distinct test conditions. The paper and its figures are excluded.",
    }
    for tag, alloy, count, flow in (
        ("cucrzr", "CuCrZr", "645", "28.0"),
        ("cu-hcp", "Cu-HCP", "151", "36.5"),
    ):
        cid = "kringe23-" + tag
        loc = "§4, pp. 10–11, " + alloy + " panel"
        b.condition(
            cid,
            alloy,
            "unspecified",
            "coated panel, prior heat treatment unknown",
            "48 × 230 × 20 mm, 1 mm test wall",
            _TMF,
        )
        loading = {
            "case_id": cid,
            "mode": "panel_thermomechanical_fatigue",
            "control": "cyclic laser heating with active cooling",
            "endpoint": "final laser cycle with panel cracking",
            "surface_target_K": "800",
            "surface_tolerance_K": "3",
            "coolant": "nitrogen",
            "inlet_K": "160",
            "inlet_tolerance_K": "2",
            "outlet_bar": "55",
            "outlet_tolerance_bar": "0.5",
            "nominal_flow_per_channel_g_per_s": flow,
            "nominal_flow_tolerance_g_per_s": "0.5",
            "heat_flux_limit_W_per_m2": "24250000",
            "ramp_up_s": "30",
            "hold_s": "200",
            "ramp_down_s": "30",
            "flow_adjustments": "Reduced flow on first cycle, channels 2 and 3 increased per pp. 5–6.",
        }
        b.tables["loading"].append(
            {
                "source_id": sid,
                "condition_id": cid,
                "locator": loc,
                "life_unit": "cycle",
                "event_observed": 1,
                "details_json": json.dumps(loading, sort_keys=True),
            }
        )
        b.add(
            sid,
            cid,
            "tmf_cycles",
            count,
            "1",
            locator=loc,
            method="panel_thermomechanical_fatigue",
            statistic="single panel endpoint",
            n="1",
            history={"wall_mm": "1", "channels": "7", "surface_target_K": "800"},
            notes=_TMF,
            steps=("Summary count checked against final thermal image cycle label.",),
        )


def build():
    with localcontext(Context(prec=40)):
        b = ObservationRows(_TRACK, {"1": ("1", 1)}, {})
        _infrared(b)
        _panels(b)
        return canonical(b.result())


if __name__ == "__main__":
    from opensolids.observations._surface_tests import SURFACE_TESTS_SHA256

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    raw = build()
    if sha256(raw).hexdigest() != SURFACE_TESTS_SHA256:
        raise IntegrityError("Review the surface test pack")
    if args.write:
        PACK.write_bytes(raw)
    if raw != PACK.read_bytes():
        raise IntegrityError("Rebuild surface_tests.json")
    print(f"Verified {PACK.name} ({len(raw):,} bytes)")
