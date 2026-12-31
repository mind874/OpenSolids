"""Optional local checks against the originals used for the thermomechanical pack.

No network. Requires NumPy and PyMuPDF only for this optional source audit.
See docs/thermomechanical_observations.md for file names and scope.
"""

from __future__ import annotations

import re
from hashlib import sha256

import numpy as np
import pymupdf
from expansion_observations import verify_original


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def original(raw, source):
    path = raw / source["url"].rsplit("/", 1)[1]
    blob = path.read_bytes()
    require(
        sha256(blob).hexdigest() == source["sha256"], f"Source changed: {path.name}"
    )
    return blob


def lines(page):
    return " ".join(page.get_text().replace("∕", "/").replace("±", " ± ").split())


def check_figure(image_bytes, c, rows):
    """Reacquire colors from the legend. Test median centers against recorded centroids."""
    pix = pymupdf.Pixmap(image_bytes)
    require(
        (pix.width, pix.height, pix.n) == (2994, 906, 3), "Unexpected Fig. 3 raster"
    )
    image = np.frombuffer(pix.samples, dtype=np.uint8).reshape(906, 2994, 3)
    results = {(r["condition_id"], r["temperature"]): float(r["value"]) for r in rows}
    require(len(results) == 40, "Missing Fig. 3 marker")
    errors = []
    for panel, groups in c["panels"].items():
        left, right, top, bottom = c["axes_px"][panel]
        # Independent interior y ticks and the x tick nearest each test after 25 °C.
        # Keep the inset series keys outside the measurement windows.
        ticks = (303.5, 515.5) if panel == "a" else (301, 511.5)
        for expected, y in zip((90, 70), ticks, strict=True):
            require(
                abs(50 + 60 * (bottom - y) / (bottom - top) - expected) < 0.1,
                "Fig. 3 y calibration",
            )
        for edge in (top, bottom):
            strip = image[
                round(edge) - 1 : round(edge) + 2, round(left) + 5 : round(right) - 5, 0
            ]
            require((strip < 120).sum(axis=1).max() > 1200, "Fig. 3 border")
        for label, centers in groups.items():
            lx, ly = c["legend_xy_px"][label]
            color = np.median(image[ly - 3 : ly + 4, lx - 3 : lx + 4], axis=(0, 1))
            for t, center in zip(c["temperatures_C"], centers, strict=True):
                x = round(left + (right - left) * t / 800)
                if t >= 100:
                    y0 = round(bottom) + 3
                    require(
                        np.count_nonzero(image[y0 : y0 + 6, x - 3 : x + 4, 0] < 140)
                        > 10,
                        "Missing Fig. 3 x tick",
                    )
                start = 400 if (panel == "b" and t == 600) else 130
                rgb = image[start:580, x - 8 : x + 9]
                distance = np.linalg.norm(rgb - color, axis=2)
                # Use an alternate color threshold and window to test stability.
                for radius, limit in ((4, 22), (6, 35), (8, 50)):
                    mask = distance[:, 8 - radius : 9 + radius] < limit
                    # Ignore isolated JPEG edge pixels on the other blue trace.
                    # Require a marker core spanning at least three columns and two rows.
                    core = mask.sum(axis=1) >= 3
                    paired = core & (np.r_[core[1:], False] | np.r_[False, core[:-1]])
                    yy, xx = np.where(mask & paired[:, None])
                    require(
                        len(yy) > 42
                        and np.ptp(yy) < 21
                        and abs(float(xx.mean()) - radius) < 2,
                        f"Ambiguous Fig. 3 marker {label} at {t}",
                    )
                    y = float(np.median(yy)) + start
                    require(abs(y - center) < 1.6, f"Marker center {label} at {t}")
                    errors.append(
                        abs(
                            50
                            + 60 * (bottom - y) / (bottom - top)
                            - results["tm-lpbf-" + label, str(t)]
                        )
                    )
    require(max(errors) < 0.2 and len(errors) == 120, "Review GRCop marker readings")
    print(
        f"Checked 40 GRCop markers at three thresholds. Largest difference {max(errors):.3f} mm²/s"
    )


def chierici(document, c, rows):
    page = document[9]
    text = lines(page)
    for label in (
        "Experimental values with standard error",
        "0.2% proof stress",
        "Hot rolled Horizontal Inclined Vertical",
        "0.36 0.30 0.25 0.20 0.15 0.10 0.05 0.00",
        "H HV Incl VH",
    ):
        require(label in text, f"Fig. 10 header {label}")
    # Select PDF paths geometrically. Avoid object sequence numbers and clipped hatch strokes.
    drawings = page.get_drawings()
    by_key = {
        "E": (110, 215.7),
        "sigma_y": (257, 215.7),
        "sigma_uts": (404, 215.7),
        "nu": (409.5, 390.2),
    }
    for key, (x0, baseline) in by_key.items():
        control = c[key]
        bars = sorted(
            (
                d["rect"]
                for d in drawings
                if d["fill"]
                and 7 < d["rect"].width < 15
                and d["rect"].height > 32
                and abs(d["rect"].y1 - baseline) < 0.5
                and x0 < d["rect"].x0 < x0 + 105
            ),
            key=lambda r: r.x0,
        )
        require(len(bars) == 4, f"Fig. 10 bar count for {key}")
        ticks = []
        caps = [[] for _ in bars]
        for path in drawings:
            if path["type"] != "s" or len(path["items"]) < 4:
                continue
            for item in path["items"]:
                if item[0] != "l":
                    continue
                a, z = item[1:]
                if abs(a.y - z.y) > 0.01:
                    continue
                if (
                    abs(a.x - x0) < 0.5
                    and 0.6 < a.x - z.x < 1.3
                    and baseline - 154 < a.y < baseline + 1
                ):
                    ticks.append(a.y)
                if 6 < abs(a.x - z.x) < 8:
                    for bar, ends in zip(bars, caps, strict=True):
                        if (
                            abs((bar.x0 + bar.x1 - a.x - z.x) / 2) < 0.5
                            and abs(bar.y0 - a.y) < 10
                        ):
                            ends.append(a.y)
        for p, q in (
            (sorted(ticks), control["ticks_y"]),
            ([b.y0 for b in bars], control["top_y"]),
            (
                [v for ends in caps for v in sorted(ends)],
                [v for ends in control["caps_y"] for v in ends],
            ),
        ):
            require(
                np.allclose(p, q, rtol=0, atol=0.011),
                f"Check Fig. 10 geometry for {key}",
            )
        # Independent calibration with *all* ticks, instead of the endpoints only.
        scale = (
            [0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.30, 0.36]
            if key == "nu"
            else np.linspace(0, control["maximum"], len(ticks))
        )
        m, b = np.polyfit(sorted(ticks, reverse=True), scale, 1)
        for rect, ends, label in zip(
            bars,
            caps,
            ("H", "HV", "Incl", "VH")
            if key == "nu"
            else ("Hot rolled", "Horizontal", "Inclined", "Vertical"),
            strict=True,
        ):
            cid = (
                "tm-316l-"
                + ("gauge-" if key == "nu" else "")
                + label.lower().replace(" ", "-")
            )
            (row,) = [
                r for r in rows if r["property"] == key and r["condition_id"] == cid
            ]
            tolerance = {"nu": 0.002, "E": 1, "sigma_y": 3, "sigma_uts": 3}[key]
            require(
                abs(m * rect.y0 + b - float(row["value"])) < tolerance
                and abs(abs(m) * np.ptp(ends) / 2 - float(row["uncertainty"]))
                < tolerance / 2,
                cid,
            )
    print("Checked 16 unwelded base-metal bars and their standard error caps")


def check_pdf(raw, sid, source, c, rows):
    with pymupdf.open(stream=original(raw, source), filetype="pdf") as doc:
        if sid == "tm-promakhov":
            require(
                "CC BY" in lines(doc[0]) and "licenses/by/4.0" in lines(doc[0]), sid
            )
            text = lines(doc[2])
            match = re.search(
                r"measured by hydrostatic weighing, was .{1,4} = ([0-9.]+) g/cm3", text
            )
            require(
                match
                and len(rows) == 1
                and match[1] == rows[0]["value"]
                and "Direct laser deposition" in text
                and "1300 W" in text
                and "Inconel 625" in text,
                sid,
            )
            return
        require(
            any(
                link.get("uri") == "http://creativecommons.org/licenses/by/4.0/"
                for page in doc
                for link in page.get_links()
            ),
            sid,
        )
        if sid == "tm-chierici":
            chierici(doc, c["chierici"], rows)
            return
        p5, p6, p8 = (lines(doc[i]) for i in (4, 5, 7))
        require(
            "(0.54 ± 0.01) J/(kg ⋅K)" in p6 and "ambient temperature" in lines(doc[2]),
            sid,
        )
        for label, values in c["tosto"].items():
            require(f"({values['rho']} ± 0.01) g/cm3 for “{label}”" in p5, label)
            require(
                f"({values['diffusivity']} ± 0.01) mm2/s for “{label}”" in p6, label
            )
            for key in ("k", "uts"):
                v, err = values[key]
                require(f"{label} {v} ({err})" in p6, label)
            v, err = values["uts_prose"]
            require(f"({v} ± {err}) MPa" in p8, label)
        print(
            "Checked filament specimen values, including the printed Cp unit and conflicting UTS summaries"
        )


def adamczyk(raw, c, source):
    """Cross-check selected columns against the full numerical transcription, including adjacent columns."""
    original(raw, {"url": c["figure13_url"], "sha256": c["figure13_sha256"]})
    text = (raw / "adamczyk-table3.txt").read_text(encoding="utf-8")
    require(
        "M300 Ti5553 IN625 Ti6Al4V 316L" in " ".join(text.split()),
        "Adamczyk header order",
    )
    values = re.findall(r"\d+\.\d+", text)
    require(
        sha256(" ".join(values).encode()).hexdigest() == source["sha256"]
        and len(values) == 64,
        "Check all Table 3 cells, including the two aggregates",
    )
    require(
        [[values[j + i] for i in (0, 3, 5)] for j in range(0, 54, 6)] == c["table3"]
        and [values[56], values[58]] == c["pooled_mean"]
        and [values[61], values[63]] == c["pooled_sd"],
        "Check Table 3 selection",
    )
    print(
        "Verified the full Table 3 numerical transcription and the Fig. 13 image digest"
    )


def verify(controls, payload, raw):
    rows = payload["tables"]["observations"]
    for sid, source in controls["sources"].items():
        group = [r for r in rows if r["source_id"] == sid]
        if sid == "tm-chen":
            check_figure(original(raw, source), controls["chen"], group)
        elif sid == "tm-adamczyk":
            adamczyk(raw, controls["adamczyk"], source)
        else:
            check_pdf(raw, sid, source, controls, group)
    verify_original(raw)
