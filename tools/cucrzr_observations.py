"""Reconcile CuCrZr source tables and figure markers with a frozen research index.

No network. Use --raw .research-work to independently locate all selected symbols
in the archived publisher figures and check the tensile curve coordinates.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src/opensolids/observations/_cucrzr"
sys.path[:0] = [str(OUT.parent), str(OUT)]
from _pin import CUCRZR_SHA256
from _pins import RESEARCH_SHA256
from _storage import checked_id, snapshot
from observations_pilot import LICENSE, require

CAN = "lc-candela"
XIE = "lc-xie"
DOCUMENTS = {
    CAN: (
        "candela2024.json",
        "f3675091faa73b1019920cc536b98b9446026d17f74b3cdab8e3dc5ef1f37887",
    ),
    XIE: (
        "xie2025.json",
        "7be1dd1d5c1d93f08323fcb7601eef15463d765f332757af1f78dda43590761f",
    ),
}
CREDITS = {
    CAN: {
        "doi": "10.1016/j.jnucmat.2024.155135",
        "authors": "Valentina Candela, Luca Zanini, Marialaura Tocci, Massimiliano Bonesso, Carlo Scian, Mourad El Idrissi, Giacomo Favero, Michele Ballan, Stefano Corradetti, Razvan Dima, Girogio Keppel, Simone Mancin, Adriano Pepato and Piergiorgio Sonato",
        "version": "Journal of Nuclear Materials 597 (2024) 155135",
        "sha256_basis": "Normalized transcription of Tables 2 and 3 and the comparison from the conclusion in tools/data/candela2024.json. The PDF bytes are not archived.",
        "changes": "Regrouped the direction-specific tensile and thermal results. Added SI conversions, sample counts, uncertainty labels and a hold for conflicting average strength.",
    },
    XIE: {
        "doi": "10.1016/j.jmrt.2025.10.172",
        "authors": "Haofeng Xie, Xiangpeng Tang, Fujia Sun, Rui Zhao, Gangqiang Li, Chao Zhang, Guoliang Huang, Shaoli Fu, Bo Peng, Liyan Dong, Hao Chu, Honglei Zhou, Xiaohong Chen and Ping Liu",
        "version": "Journal of Materials Research and Technology 39 (2025), 5468–5479",
        "sha256_basis": "Normalized controls in tools/data/xie2025.json, including the approximate density input and three publisher figure digests. Full article bytes are not archived.",
        "changes": "Selected the authors’ CuCrZr series. Transcribed results, digitized original markers, cross-checked plotted tensile and thermal data and added SI conversions, flags and holds.",
    },
}
HOLDS = {
    "candela-average": "The two as-built UTS means in Table 2 average to 235.18 MPa. The conclusion gives 253 MPa. Confirm the directional numbers before use.",
    "xie-ambient": "The 25 °C conductivity uses a heat capacity taken from a different source. No matching calorimetry was established here.",
    "xie-inputs": "At 100 °C the published rounded inputs imply about 329 W/(m·K). Figure 2d gives about 320. Check the inputs and their rounding.",
    "xie-peak": "At 25 °C the reported UTS and Figure 3 peak are about 585 MPa. Figure 11a shows about 566 MPa. The plotted and reported results disagree.",
    "xie-conflict": "The abstract and discussion give 180 MPa. Table 4 gives 199 MPa. Do not average.",
    "xie-ablation": "The authors report current-induced ablation during testing at 700 °C. Verify specimen integrity and thermal history.",
    "xie-extension": "At 700 °C the text gives 3.8% and Figure 3 ends near 3.9%. Figure 11c places its marker near 8.7%.",
}
UNITS = {
    "g/cm^3": ("kg/m^3", "1000"),
    "MPa": ("Pa", "1e6"),
    "GPa": ("Pa", "1e9"),
    "%": ("1", "0.01"),
    "W/(m*K)": ("W/(m*K)", "1"),
    "mm^2/s": ("m^2/s", "1e-6"),
    "J/(g*K)": ("J/(kg*K)", "1000"),
}
METHODS = {
    "cp": "differential_scanning_calorimetry",
    "diffusivity": "laser_flash",
    "k": "conductivity_from_diffusivity_cp_density",
}


def document(sid):
    filename, digest = DOCUMENTS[sid]
    raw = (ROOT / "tools/data" / filename).read_bytes()
    require(sha256(raw).hexdigest() == digest, f"Review {filename}")
    return json.loads(raw)


def check_units(row):
    si, scale = UNITS[row["unit"]]
    require(row["unit_SI"] == si, "Unexpected SI dimension")
    for field in ("value", "uncertainty"):
        expected = Decimal(row[field]) * Decimal(scale) if row[field] else None
        actual = row[field + "_SI"]
        if expected is None:
            require(actual is None, "Unexpected uncertainty")
        else:
            require(math.isclose(actual, float(expected), rel_tol=1e-14), row["row_id"])


def candela(rows, source):
    # Table 2 gives means across bars. Table 3 averages three heat fluxes on one bar.
    columns = (
        ("sigma_uts", "MPa"),
        ("sigma_y", "MPa"),
        ("elongation", "%"),
        ("E", "GPa"),
    )
    cells = {}
    for hours, direction, *values in source["table_2"]:
        cid = f"lc-candela-{hours}{direction[0]}"
        for (prop, unit), entry in zip(columns, values, strict=True):
            cells[cid, prop] = (
                entry,
                unit,
                2 if cid == "lc-candela-1h" else 3,
                "standard deviation",
            )
    for direction, *values in source["table_3"]:
        for hours, entry in zip((0, 1, 3, 6), values, strict=True):
            cells[f"lc-candela-{hours}{direction[0]}-k", "k"] = (
                entry,
                "W/(m*K)",
                1,
                "Reported ±, type unspecified",
            )
    require(len(cells) == len(rows) == 40, "Unexpected Table 2/3 inventory")
    mean = (
        sum(
            Decimal(cells["lc-candela-0" + direction, "sigma_uts"][0].split("±")[0])
            for direction in ("h", "v")
        )
        / 2
    )
    require(
        mean == Decimal("235.18")
        and source["as_built_uts_direction_average_in_conclusion_MPa"] == 253,
        "Review the as-built directional UTS discrepancy",
    )
    for row in rows:
        cid, p = row["condition_id"], row["property"]
        entry, unit, count, kind = cells.pop((cid, p))
        require(
            row["T_K"] is None and row["temperature"] == row["temperature_unit"] == "",
            cid,
        )
        require(
            Decimal(entry.split("±")[0]) == Decimal(row["value"])
            and Decimal(entry.split("±")[1]) == Decimal(row["uncertainty"])
            and row["unit"] == unit
            and row["uncertainty_kind"] == kind
            and int(row["n"]) == count
            and row["basis"] == "measured",
            entry,
        )
        holds = []
        if p == "sigma_uts" and cid in ("lc-candela-0h", "lc-candela-0v"):
            holds.append("candela-average")
        history = {
            "cell": entry,
            "test_temperature": "unknown",
            "machined": True,
            "samples": count,
        }
        if p == "k":
            method = "guarded_comparative_longitudinal_heat_flow"
            history.update(
                heat_flux_count=3, reference="pure Cu", standard="ASTM E1225-20"
            )
        else:
            method = "uniaxial_tensile"
            history.update(
                strain_measurement="knife-edge extensometer",
                crosshead_mm_min=[1, 2],
                yield_definition="unspecified",
            )
        yield (
            row,
            {
                "method": method,
                "history": history,
                "transformations": [
                    "Retained the original directional mean and uncertainty definition."
                ],
            },
            holds,
        )


def linear(x, x0, x1, v0, v1):
    return v0 + (x - x0) * (v1 - v0) / (x1 - x0)


def conductivity_check(index, source):
    # g/cm^3 x J/(g K) x mm^2/s has a net SI conversion factor of exactly 1.
    rho = source["conductivity_density_control"]
    require(
        rho["unit"] == "g/cm^3" and rho["temperature"] == "unspecified", "Density basis"
    )
    result = {}
    for t in source["thermal_temperatures_degC"]:
        if t == 25:
            continue
        cp, d, k = (index[p, t] for p in ("cp", "diffusivity", "k"))
        require(
            (cp["unit"], d["unit"], k["unit"]) == ("J/(g*K)", "mm^2/s", "W/(m*K)"),
            "Conductivity closure units",
        )
        implied = Decimal(rho["value"]) * Decimal(cp["value"]) * Decimal(d["value"])
        residual = implied - Decimal(k["value"])
        require(
            residual == Decimal("9.2377") if t == 100 else abs(residual) < 2,
            f"Check k at {t} °C against the approximate density and rounded inputs",
        )
        result[t] = {
            "density_control": rho,
            "readings_cp_J_per_gK_and_D_mm2_per_s": [cp["value"], d["value"]],
            "implied_W_per_mK": float(implied),
            "implied_minus_source_W_per_mK": float(residual),
            "rule": "Diagnostic from rounded inputs only. Density test temperature unspecified.",
        }
    return result


def xie(rows, source):
    index = {(r["property"], int(r["temperature"])): r for r in rows}
    require(len(rows) == len(index) == 35, "Unexpected Xie inventory")
    require(
        source["table_4_600_degC_uts_MPa"] == 199
        and Decimal(index["sigma_uts", 600]["value"]) == 180,
        "Review the conflicting 600 °C tensile strengths",
    )
    closures = conductivity_check(index, source)
    for prop, pan in source["panels"].items():
        thermal = prop in METHODS
        temps = source[
            "thermal_temperatures_degC" if thermal else "tensile_temperatures_degC"
        ]
        x0, x1, t0, t1, y0, y1, v0, v1, tol = pan["calibration"]
        for i, (t, xy) in enumerate(zip(temps, pan["markers"], strict=True)):
            if xy is None:  # The 25 °C cp marker is from a different publication.
                require((prop, t) == ("cp", 25), "Exclusion changed")
                continue
            row = index.pop((prop, t))
            key = "thermal" if thermal else "rt" if t == 25 else "hot"
            require(
                row["condition_id"] == "lc-xie-" + key
                and row["T_K"] == float(Decimal(t) + Decimal("273.15"))
                and row["temperature_unit"] == "degC"
                and row["unit"] == pan["unit"],
                (prop, t),
            )
            x, y = xy
            require(
                abs(linear(x, x0, x1, t0, t1) - t) < 2, "Unexpected marker temperature"
            )
            marker = linear(y, y0, y1, v0, v1)
            holds = []
            if prop == "sigma_uts" and t == 25:
                holds.append("xie-peak")
            elif prop == "elongation" and t == 700:
                holds.append("xie-extension")
            else:
                require(abs(marker - float(row["value"])) <= tol, (prop, t, marker))
            if prop == "k" and t in (25, 100):
                holds.append("xie-ambient" if t == 25 else "xie-inputs")
            if prop == "sigma_uts" and t == 600:
                holds.append("xie-conflict")
            if not thermal and t == 700:
                holds.append("xie-ablation")
            hist = {
                "figure": pan["panel"],
                "pixel": xy,
                "marker": "green star, present work",
                "control_in_source_units": round(marker, 4),
                "comparison_tolerance": tol,
                "calibration": dict(
                    zip(
                        source["panel_calibration_fields"],
                        pan["calibration"],
                        strict=True,
                    )
                ),
                "underlying_basis": "derived" if prop == "k" else "measured",
            }
            if prop == "k" and t in closures:
                hist["thermal_balance"] = closures[t]
            if not thermal:
                require(row["n"] == "4", "Unexpected test count")
                hist.update(
                    aggregation="unspecified",
                    yield_definition="unspecified",
                    current_induced_ablation_reported=t == 700,
                )
            if row["basis"] == "digitized":
                require(
                    "read-off" in row["uncertainty_kind"]
                    and float(row["uncertainty"]) == tol
                    and f"Fig. {pan['panel']}" in row["locator"],
                    (prop, t),
                )
                steps = [
                    "Digitized the authors’ marker. The tolerance describes the reading only."
                ]
            else:
                if thermal:
                    val = source["reported_thermal"][prop][str(t)]
                    require(row["basis"] == hist["underlying_basis"], (prop, t))
                else:
                    a, b, c, d, e, f, g, h = source["figure_3_axes"]
                    if prop == "sigma_uts":
                        val = source["reported_uts_MPa"][i]
                        peak = source["figure_3_peak_px"][i]
                        require(
                            abs(linear(peak[1], e, f, g, h) - val) < 5,
                            "Check curve peak",
                        )
                        hist.update(figure_3_peak_px=peak)
                    else:
                        require(prop == "elongation", "Unexpected tensile property")
                        val = source["reported_elongation_pct"][i]
                        last = source["figure_3_last_px"][i]
                        require(
                            abs(linear(last[0], a, b, c, d) - float(val)) < 0.55,
                            "Check terminal strain",
                        )
                        hist.update(figure_3_last_px=last)
                require(
                    Decimal(str(val)) == Decimal(row["value"])
                    and not row["uncertainty"],
                    (prop, t),
                )
                steps = [
                    "Cross-checked the reported result against the authors’ graphics. No reported reading was replaced by a digitization."
                ]
            yield (
                row,
                {
                    "method": METHODS.get(prop, "uniaxial_tensile"),
                    "history": hist,
                    "transformations": steps,
                },
                holds,
            )
    require(not index, "Missing marker")


def check_figures(raw, source):
    import pymupdf

    pictures = {}
    for number, digest in source["images"].items():
        content = (raw / "light_copper" / f"xie-{number}.jpg").read_bytes()
        require(sha256(content).hexdigest() == digest, "Changed Xie figure " + number)
        pictures[number] = pymupdf.Pixmap(content)
    for panel in source["panels"].values():
        num = panel["panel"][:-1]
        image = pictures[num]
        radius = 23 if num == "11" else 16
        for xy in panel["markers"]:
            if xy is None:
                continue
            x, y = xy
            # Re-locate the marker centroid without capturing the black lines
            # or previous studies' blue circles, squares and outlined triangles.
            offsets = []
            for i in range(-radius, radius + 1):
                for j in range(-radius, radius + 1):
                    red, green, blue = image.pixel(x + i, y + j)
                    if green > 120 and green - red > 85 and green - blue > 65:
                        offsets.append((i, j))
            count = len(offsets)
            require(
                count > 200
                and all(
                    abs(sum(pair[d] for pair in offsets)) < count * 1.5 for d in (0, 1)
                ),
                (num, xy),
            )
    # Independent stress curve check at the peak and final recorded strain.
    colors = [
        (80, 80, 80),
        (238, 100, 100),
        (5, 96, 220),
        (35, 172, 105),
        (205, 156, 15),
        (175, 110, 216),
    ]
    for points in ("figure_3_peak_px", "figure_3_last_px"):
        for (x, y), color in zip(source[points], colors, strict=True):
            require(
                any(
                    math.dist(pictures["3"].pixel(x + i, y + j), color) < 65
                    for i in range(-3, 4)
                    for j in range(-3, 4)
                ),
                (points, x, y),
            )


def build(database, raw=None):
    tables, digest = snapshot(database)
    require(digest == RESEARCH_SHA256, "Unexpected research snapshot")
    data = {k: [] for k in tables}
    credits, support, details = {}, {}, {}
    condition_ids = set()
    for sid, verify in ((CAN, candela), (XIE, xie)):
        controls = document(sid)
        (record,) = [s for s in tables["sources"] if s["source_id"] == sid]
        credit = credits[sid] = dict(
            CREDITS[sid],
            locator=controls["locator"],
            license="© the authors. CC BY 4.0",
            license_url=LICENSE,
        )
        require(
            record["doi"] == credit["doi"] == controls["doi"]
            and record["rights"].startswith("CC BY 4.0")
            and not record["sha256"],
            "Check study terms and edition",
        )
        record.update(sha256=DOCUMENTS[sid][1], notes=credit["sha256_basis"])
        data["sources"].append(record)
        support[sid] = [
            {
                "url": record["url"],
                "locator": credit["sha256_basis"],
                "sha256": record["sha256"],
            }
        ]
        if sid == XIE:
            for num, fig in controls["images"].items():
                support[sid].append(
                    {
                        "url": f"https://ars.els-cdn.com/content/image/1-s2.0-S2238785425027139-gr{num}_lrg.jpg",
                        "locator": "Publisher JPEG for Figure " + num,
                        "sha256": fig,
                    }
                )
            # Validate the density attached to the same study in reviewed_research.
            # It is an input for the closure check, outside the 35 selected markers.
            (rho,) = [
                r
                for r in tables["observations"]
                if r["source_id"] == sid and r["property"] == "rho"
            ]
            check_units(rho)
            require(
                all(
                    rho[f] == controls["conductivity_density_control"][f]
                    for f in ("locator", "statistic", "value", "unit")
                )
                and rho["T_K"] is None
                and not rho["temperature"]
                and rho["condition_id"] == "lc-xie-thermal",
                "Review approximate density input",
            )
            if raw is not None:
                check_figures(raw, controls)
        selected = [
            r
            for r in tables["observations"]
            if r["source_id"] == sid and r["property"] != "rho"
        ]
        for row, detail, holds in verify(selected, controls):
            uid = checked_id(row)
            check_units(row)
            require(
                uid not in details
                and set(filter(None, row["hold_ids"].split("|"))) <= set(holds),
                uid,
            )
            details[uid] = detail
            condition_ids.add(row["condition_id"])
            row["hold_ids"] = "|".join(holds)
            flags = row["flags"].split("|")
            # Keep the original absence of archived full-text bytes visible.
            require("file unverified" in flags, "Changed source access")
            if holds and "specific hold" not in flags:
                flags.append("specific hold")
            row["flags"] = "|".join(flags)
            data["observations"].append(row)
            data["row_holds"].extend({"row_id": uid, "rule": key} for key in holds)
    data["holds"] = [{"rule": rule, "reason": reason} for rule, reason in HOLDS.items()]
    data["conditions"] = [
        r for r in tables["conditions"] if r["condition_id"] in condition_ids
    ]
    data["screening"] = [
        {"row_id": r["row_id"], "split_block": r["split_block"]}
        for r in tables["screening"]
        if r["row_id"] in details
    ]
    require(
        len(data["conditions"]) == len(condition_ids) == 19
        and all(
            c["family"] == "CuCrZr" and c["route"] == "LPBF" for c in data["conditions"]
        ),
        "Check CuCrZr identities",
    )
    require(
        len(details) == len(data["screening"]) == 75
        and len({r["row_id"] for r in data["row_holds"]}) == 9
        and Counter(h["rule"] for h in data["row_holds"])
        == {**dict.fromkeys(HOLDS, 1), "candela-average": 2, "xie-ablation": 3},
        "Review CuCrZr holds",
    )
    return {
        "credits": credits,
        "tables": data,
        "support": support,
        "row_details": details,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=ROOT / ".research-work/evidence.sqlite"
    )
    parser.add_argument(
        "--raw", type=Path, help="Check three publisher figures with PyMuPDF"
    )
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    pack = build(args.database, args.raw)
    blob = (
        json.dumps(pack, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        + "\n"
    ).encode()
    digest = sha256(blob).hexdigest()
    print("CuCrZr SHA-256", digest)
    require(digest == CUCRZR_SHA256, "Review the printed controls and digest")
    target = OUT / "cucrzr.json"
    if args.write:
        target.write_bytes(blob)
    require(target.read_bytes() == blob, "Check CuCrZr pack")
    print("Checked 40 direction-specific cells, 35 figure markers and 9 held records")


if __name__ == "__main__":
    main()
