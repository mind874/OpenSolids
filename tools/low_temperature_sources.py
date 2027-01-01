"""Optional verification against original low-temperature figures and tables.

This module reads only local files. Nothing here is needed to use OpenSolids.
"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path

import numpy as np


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _objects(mask):
    from scipy.ndimage import find_objects, label

    return find_objects(label(mask)[0])


def _axis(pixels, labels, *, tolerance, log=False):
    """Calibrate in pixel space. Reject inconsistent ticks before reading data."""
    u = np.array(labels, dtype=float)
    if log:
        u = np.log(u)
    require(len(u) == len(pixels), "Axis tick count")
    slope, offset = np.polyfit(u, pixels, 1)
    error = np.max(np.abs(slope * u + offset - pixels))
    require(error < tolerance, f"Axis residual {error:g} px")

    def convert(p):
        v = (np.asarray(p) - offset) / slope
        return np.exp(v) if log else v

    return convert


def _middle(span):
    return (span.start + span.stop - 1) / 2


def _sheet_centres(ink):
    """Voňka Fig. 3.4. Suppress the key, text, axes and calculated series."""
    from scipy.ndimage import distance_transform_edt, maximum_filter, minimum_filter

    def inside(mask):
        for y, x in _objects(mask):
            if (
                500 < x.start < 3340
                and 90 < y.start < 2100
                and (x.start < 1900 or y.start < 1390)
            ):
                yield x, y

    # The hollow circles enclose 35x35 pixel white regions. Some centres
    # are crossed by the trace. Their extents are more reliable than area.
    circles = [
        (_middle(x), _middle(y))
        for x, y in inside(~ink)
        if 34 <= x.stop - x.start <= 37 and 32 <= y.stop - y.start <= 36
    ]
    # The tops of the 49 px squares remain visible even when a circle
    # overlaps the bottom. The even erosion kernel is offset by half a pixel.
    squares = [
        (_middle(x) - 0.5, y.start - 12 + 24)
        for x, y in inside(minimum_filter(ink, size=(24, 44)))
    ]
    # The centroid and incenter of each equilateral triangle coincide.
    radius = distance_transform_edt(ink)
    peaks = (radius >= 18) & (radius < 21) & (radius == maximum_filter(radius, size=61))
    triangles = [(_middle(x), _middle(y)) for x, y in inside(peaks)]
    require(
        (len(squares), len(circles), len(triangles)) == (19, 22, 20), "Fig. 3.4 markers"
    )
    return {"h": squares, "x": circles, "a": triangles}


def sheet_estimates(doc, grids):
    """Compute independent, rounded estimates on a new grid in the plotted coordinates."""
    import io

    from PIL import Image

    image = doc.extract_image(608)
    require(608 in {r[0] for r in doc[28].get_images()}, "Unexpected chart panel")
    ink = np.asarray(Image.open(io.BytesIO(image["image"])).convert("L")) < 100
    require(ink.shape == (2550, 3390), "Expected the original embedded chart")
    tx = [_middle(x) for (x,) in _objects(ink[71]) if x.start > 410 and x.stop < 3350]
    ty = [_middle(y) for (y,) in _objects(ink[:, 3363])]
    ticks = [4, 5, 6, 7, 8, 9, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 200, 300]
    kelvin = _axis(tx, ticks, tolerance=1, log=True)
    conductivity = _axis(ty, [400, *reversed(ticks), 3], tolerance=1, log=True)
    output = {}
    for state, centres in _sheet_centres(ink).items():
        x, y = np.asarray(sorted(centres)).T
        t, k = kelvin(x), conductivity(y)
        grid = np.array(grids[state])
        require(
            np.all(np.diff(t) > 0) and np.all(np.diff(k) > 0), "Unexpected marker order"
        )
        require(
            kelvin(x[0] + 4) <= min(grid) < max(grid) <= kelvin(x[-1] - 4),
            "Grid outside the readable span",
        )
        values = np.exp(np.interp(np.log(grid), np.log(t), np.log(k)))
        rounded = [format(v, ".3g") for v in values]
        # Check the piecewise-linear library approximation over the entire
        # interior, including the actual marker positions, in each state.
        probes = np.unique(np.r_[np.linspace(grid[0], grid[-1], 10001), t])
        probes = probes[(probes >= grid[0]) & (probes <= grid[-1])]
        line = np.exp(np.interp(np.log(probes), np.log(t), np.log(k)))
        error = np.max(np.abs(np.interp(probes, grid, np.float64(rounded)) / line - 1))
        require(error < 0.02, f"Sheet {state} resampling error {error:.3%}")
        output[state] = rounded
    return output


# NBSIR 75-810 pp. 191–195. Axis origin and interval are in GPa, except nu.
# Coarse visual guides at 50 K spacing locate the solid 718 traces among
# X-750 dashes, labels and callouts. They are never used as ordinates.
_FIGURES = (
    (296, 2, 39, [280.7, 280.4, 279.5, 277.8, 276.0, 273.6, 271.1]),
    (86, 1, 45, [81.5, 81.3, 80.45, 79.5, 78.5, 77.4, 76.4]),
    (222.5, 2.5, 26, [211.1, 210.8, 209.1, 206.8, 204.3, 201.7, 199]),
    (182, 1, 30, [172, 172.2, 172.4, 172, 171.2, 170.3, 169.4]),
    (0.312, 0.002, 22, [0.29535, 0.29590, 0.2978, 0.2995, 0.301, 0.3025, 0.3039]),
)


def _ticks(values, min_width=2):
    return [_middle(r) for (r,) in _objects(values) if r.stop - r.start >= min_width]


def _elastic_axes(ink, levels):
    left, right = _ticks(ink.sum(0) > 800)[:2]
    top, bottom = _ticks(ink.sum(1) > 600)[:2]
    xs = np.mean(
        [
            [p for p in _ticks(ink[int(y)]) if left - 8 < p < right - 20]
            for y in (top + 24, bottom - 25)
        ],
        axis=0,
    )
    ticks = [
        [p for p in _ticks(ink[:, int(x)]) if top - 21 < p < bottom + 21]
        for x in (left + 21, right - 20)
    ]
    # There are no marker traces in the right margin. Pair the left ticks
    # with the right ticks, and account for residual skew across each scan.
    ys = np.array(
        [[min(ticks[0], key=lambda t: abs(t - y)) for y in ticks[1]], ticks[1]]
    )
    require(
        ys.shape == (2, levels) and len(xs) == 7 and np.max(abs(ys[0] - ys[1])) < 11,
        "Elastic ticks",
    )
    _axis(xs, np.arange(7) * 50, tolerance=3)
    for y in ys:
        _axis(y, np.arange(levels), tolerance=5)
    return xs, ys, left, right


def _elastic_panel(ink, panel, grid):
    from scipy.ndimage import gaussian_filter1d

    level, step, half, guide = _FIGURES[panel]
    count = (16, 12, 12, 16, 11)[panel]
    xs, ys, left, right = _elastic_axes(ink, count)
    levels = level - np.arange(count) * step
    trace = []
    for t in grid:
        require(4 <= t <= 295, "Outside the reviewed dynamic interval")
        x = np.interp(t, np.arange(7) * 50, xs)
        ticks = ys[0] + (ys[1] - ys[0]) * (x - left) / (right - left)
        mid = np.interp(np.interp(x, xs, guide), levels[::-1], ticks[::-1])
        width = 49 if panel < 2 else 7
        xx = np.arange(
            max(int(left + 13), round(x) - width),
            min(round(xs[-1]) - 2, round(x) + width),
        )
        yy = np.arange(round(mid) - half, round(mid) + half + 1)
        slope = (
            (np.interp(x + 30, xs, guide) - np.interp(x - 30, xs, guide))
            / 60
            * (-np.diff(ticks).mean() / step)
        )
        strip = ink[np.rint(yy[:, None] + (xx - x) * slope).astype(int), xx]
        support = gaussian_filter1d(strip.mean(axis=1), 2.5)
        peak = np.argmax(support * np.exp(-(((yy - mid) / half) ** 2) / 2))
        # Figures 1/2 superpose dense hollow triangles. Average the ink
        # across the local trace, not the tips, and do not infer test temperatures.
        zone = slice(None) if panel < 2 else slice(peak - 5, peak + 6)
        require(support[peak] > 0.16 and 5 <= peak < len(yy) - 5, "Lost elastic trace")
        y = np.average(yy[zone], weights=support[zone])
        trace.append(np.interp(y, ticks, levels))
    return np.array(trace)


def ultrasonic(doc, grid):
    """Read each dynamic property from its own chart and check isotropic closure."""
    import io

    from PIL import Image

    traces = []
    for i in range(5):
        smask = doc[198 + i].get_images()[1][1]
        ink = Image.open(io.BytesIO(doc.extract_image(smask)["image"]))
        traces.append(_elastic_panel(np.rot90(np.asarray(ink), -1) > 128, i, grid))
    longitudinal, shear, young, bulk, nu = traces
    require(np.max(abs(young - 2 * shear * (1 + nu))) < 0.3, "E, G and nu disagree")
    require(
        np.max(abs(bulk - longitudinal + 4 * shear / 3)) < 0.45, "B, C and G disagree"
    )
    require(np.max(abs(bulk - young / (3 - 6 * nu))) < 0.2, "B, E and nu disagree")
    return [
        [format(v, ".4f" if i == 4 else ".1f") for i, v in enumerate(row)]
        for row in zip(*traces, strict=True)
    ]


def _han(doc, xml, rows):
    from xml.etree.ElementTree import fromstring

    root = fromstring(xml)
    caption = " ".join(doc[5].get_text().split())
    labels = [
        list(r.itertext())
        for r in root.iter("tr")
        if "CuCrZr_21017" in "".join(r.itertext())
    ]
    cells = [" ".join(" ".join(s).split()) for s in labels]
    target = ["CuCrZr_21017 " + " ".join(row) for row in rows]
    require(cells == target and all(s in caption for s in target), "CuCrZr Table 1")
    require(
        "creativeco" in xml.decode().lower() and "licenses/by/4.0" in xml.decode(),
        "Han reuse terms",
    )


def _tobler(doc, rows):
    # Preserve the dash by checking all the fields at fixed locations. The
    # scan's text layer elides dashes. Never shift later entries one column.
    p = doc[107]
    text = " ".join(p.get_text().split())
    require(
        "1.342 (197.4)" in text and "0. 2% Yield" in text, "Tobler heading and summary"
    )
    tokens = [
        s[4] for s in sorted(p.get_text("words"), key=lambda a: (round(a[1]), a[0]))
    ]
    for group in ("295", "76", "4"):
        sub = [r[1:] for r in rows if r[0] == group]
        target = " ".join([group, *[x for r in sub for x in r if x]])
        require(target in text, f"Tobler {group} K")
    require(tokens.count("1.649") == 3, "Two equal test values and a repeated mean")
    cells = [s for s in p.get_text("words") if s[4] == "1.396"]
    require(
        len(cells) == 1
        and not any(
            65 < w[0] < 120 and abs(w[1] - cells[0][1]) < 4 for w in p.get_text("words")
        ),
        "Unexpected second 295 K yield",
    )


def _hust(doc, rows):
    from math import exp, log

    import pymupdf

    # Fixed crop stops before Hastelloy X. Normalize only the known OCR
    # defects, checking even the number of trailing decimals against the scan.
    text = " ".join(doc[4].get_text(clip=pymupdf.Rect(0, 92, 251, 482)).split())
    for old, new in (
        ("2. 16", "2.16"),
        ("12. 1", "12.1"),
        ("1I0", "110"),
        ("1.1I2", "1.112"),
        ("1. lIS", "1.115"),
        ("1.1I8", "1.118"),
    ):
        text = text.replace(old, new)
    require(text.split() == [x for row in rows for x in row], "Transport Table 8")

    def within_rounding(value, printed):
        return abs(value - float(printed)) <= 0.50001 * 10 ** -len(
            printed.split(".")[1]
        )

    # Journal pp. 270–271. A check only. No corrected equation is shipped.
    a = (
        -5.46241719,
        7.39689278,
        -4.16174867,
        1.26896416,
        -0.220152847,
        0.0204649099,
        -0.000791806469,
    )
    b = (
        1.12285087,
        -0.0783810447,
        0.0563890447,
        -0.0193288570,
        0.00296162062,
        -0.000150481839,
    )
    c = (
        54.8360101,
        -301.984465,
        685.469757,
        -768.205488,
        456.243644,
        -147.829752,
        24.8887223,
        -1.70855972,
    )
    # Table 9 uses the same normal-silver reference, so differencing the
    # tabulated absolute values cancels the reference term. Use only the
    # shared temperatures. The final 300 K row belongs to Hastelloy X alone.
    other_t = (
        doc[4]
        .get_text(clip=pymupdf.Rect(258, 90, 295, 468))
        .replace("llO", "110")
        .split()
    )
    other_s = [
        "".join(line.split()).replace(".ll", ".11")
        for line in doc[4].get_text(clip=pymupdf.Rect(445, 90, 500, 468)).splitlines()
        if line.strip()
    ]
    require(other_t == [row[0] for row in rows], "Hastelloy X comparison grid")
    # Table 5, thermopower coefficients. Used only for this diagnostic.
    c_x = (
        32.0187561,
        -206.088289,
        488.192143,
        -564.341813,
        335.752457,
        -107.878568,
        17.9312534,
        -1.21659772,
    )
    residuals = []
    for (t, k, r, l_ratio, s), other in zip(rows, other_s, strict=True):
        x = log(int(t))
        log_k = sum(v * x**i for i, v in enumerate(a, 2))
        fit_k = exp(log_k)
        fit_r = sum(v * x**i for i, v in enumerate(b))
        # At 65 K, the rounded coefficients give 5.865003895 against
        # 5.86 in the table. Bound the log error by half a last place on
        # each printed coefficient instead of changing the source value.
        if not within_rounding(fit_k, k):
            last_places = (1e-8, 1e-8, 1e-8, 1e-8, 1e-9, 1e-10, 1e-12)
            error = sum(v * x**i / 2 for i, v in enumerate(last_places, 2))
            require(
                t == "65" and k == "5.86" and exp(log_k - error) < 5.865 < fit_k,
                f"Thermal fit {t}",
            )
        require(
            within_rounding(fit_r, r) and not within_rounding(fit_r * x * x, r),
            f"Resistivity check {t}",
        )
        require(
            within_rounding(fit_k * fit_r * 100 / int(t), l_ratio), f"Lorenz ratio {t}"
        )
        u = int(t) / 10 + 1
        trial = sum(v * log(u) ** i for i, v in enumerate(c, 1)) / u
        require(not within_rounding(trial, s), f"Revisit thermopower discrepancy {t}")
        trial_x = sum(v * log(u) ** i for i, v in enumerate(c_x, 1)) / u
        # Each printed column has 0.005 µV/K rounding resolution on either
        # side. The factor below is a hypothesis, never used for lookup.
        diff = float(s) - float(other)
        residuals.append(abs(diff - 0.1 * (trial - trial_x)))
    require(
        len(residuals) == 39 and max(residuals) < 0.01,
        "Shared-reference thermopower differences",
    )
    print(
        f"Thermopower diagnostic, 39 paired differences. Maximum residual {max(residuals):.5f} µV/K. Absolute scale remains on hold."
    )


def _ahmad(jpeg, rows):
    import io

    from PIL import Image
    from scipy.ndimage import distance_transform_edt

    r, g, b = np.asarray(
        Image.open(io.BytesIO(jpeg)).convert("RGB"), dtype=int
    ).transpose(2, 0, 1)
    black = (r < 95) & (g < 95) & (b < 95)
    red = (r > 110) & (g < 100) & (b < 100)
    blue = (b > 100) & (r < 80) & (g < 80)
    ticks = [p for p in _ticks(black[1493], 1) if 215 < p < 1065]
    x_value = _axis(ticks, range(-200, 1001, 200), tolerance=1)
    y_value = _axis(
        [p for p in _ticks(black[:, 233], 1) if 795 < p < 1500 and abs(p - 917) > 3],
        range(2000, -1, -400),
        tolerance=1,
    )
    for temp, *values in rows:
        for mask, expected, divisor, step in zip(
            (red, black, blue), values, (1, 1, 10), (10, 10, 1), strict=True
        ):
            x = 229 if temp == "-195" else 382
            radius = distance_transform_edt(mask[850:1440, 190:470])[
                :, x - 210 : x - 170
            ]
            require(10 < radius.max() < 15, "Fig. 5b marker identity")
            cy, cx = np.argwhere(radius >= radius.max() - 0.4).mean(axis=0)
            require(abs(x_value(cx + x - 20) - int(temp)) < 2, "Marker temperature")
            reading = y_value(cy + 850) / divisor
            require(
                round(reading / step) * step == int(expected),
                f"Fig. 5b {temp}, {reading:g}",
            )


def _umezawa(doc, digest, info, slides):
    import io

    from PIL import Image
    from scipy.ndimage import gaussian_filter, maximum_filter

    # The download cover is personalized. Hash the scientific text and
    # figure pixels instead. Never ingest that cover or embed the artwork.
    pages = list(doc)[-8:]
    content = "\n".join(" ".join(p.get_text().split()) for p in pages).encode()
    images = [
        Image.open(
            io.BytesIO(doc.extract_image(pages[i].get_images()[0][0])["image"])
        ).convert("L")
        for i in (3, 4, 5, 6)
    ]
    require(
        sha256(content + b"".join(img.tobytes() for img in images)).hexdigest()
        == digest,
        "Umezawa body or charts changed",
    )
    require(
        b"Creative Commons Attribution 3.0" in content and b"3.5 K to 60 K" in content,
        "Umezawa scope",
    )
    tensile, ratios, _, thermal = [255 - np.asarray(img) for img in images]
    strength = _axis([14, 57, 99, 142, 185], [800, 700, 600, 500, 400], tolerance=0.6)
    pct = _axis([236, 287, 339, 390, 441], [80, 60, 40, 20, 0], tolerance=0.6)

    # Independent vector geometry from ICMC slide 6 resolves overlapping
    # hollow circles, triangles and squares. Do not count a second campaign.
    markers = {}
    for drawing in slides[5].get_drawings():
        rect = drawing["rect"]
        if not (3 <= rect.width < 10 and 2 < rect.height < 12):
            continue
        for group, x in zip(("4", "77", "293"), (77.7, 134.1, 301.6), strict=True):
            if abs((rect.x0 + rect.x1) / 2 - x) > 2:
                continue
            parts = drawing["items"]
            reduction = (
                "40" if len(parts) == 7 else ("60" if parts[1][0] == "l" else "20")
            )
            markers.setdefault((reduction, group), []).append((rect.y0 + rect.y1) / 2)
    for row, ys in zip(info["tensile"]["rows"], info["marker_y_px"], strict=True):
        reduction, t, proof, uts, elongation, area = row
        x = {"4": 85, "77": 148, "293": 331}[t]
        require(
            all(
                np.count_nonzero(tensile[y - 4 : y + 5, x - 4 : x + 5] > 160) >= 4
                for y in ys
            ),
            f"Missing tensile marker {row}",
        )
        cells = [str(round(strength(y) / 5) * 5) for y in ys[:2]] + [
            str(round(pct(y))) for y in ys[2:]
        ]
        require(cells == row[2:], f"Tensile readout {row}")
        center = np.array(sorted(markers[(reduction, t)])).reshape(4, -1).mean(1)
        slide = np.r_[
            (257.35 - center[:2]) * 400 / (257.35 - 101.3) + 400,
            (489.5 - center[2:]) * 80 / (489.5 - 303.71),
        ]
        require(
            np.all(
                np.abs(slide - np.float64([uts, proof, area, elongation]))
                < [6, 6, 1.5, 1.5]
            ),
            f"Conflicting ICMC slide {row}",
        )
        # Independently calibrate Fig. 5, whose ordinate is proof / UTS.
        x_ratio = {"4": 104, "77": 175, "293": 387}[t]
        y_ratio = {
            "4": {"20": 103, "40": 103, "60": 103},
            "77": {"20": 74, "40": 103, "60": 103},
            "293": {"20": 33, "40": 43, "60": 53},
        }[t][reduction]
        require(
            np.any(ratios[y_ratio - 4 : y_ratio + 5, x_ratio - 4 : x_ratio + 5] > 160)
            and abs(int(proof) / int(uts) - (1 - (y_ratio - 15) * 0.3 / 343)) < 0.013,
            "Fig. 5 proof ratio",
        )

    kelvin = _axis([68, 182, 295, 409], [1, 10, 100, 1000], tolerance=0.4, log=True)
    conductivity = _axis([103, 206, 308], [1000, 100, 10], tolerance=0.4, log=True)
    filtered = gaussian_filter(thermal.astype(float), 0.4)
    peaks = filtered == maximum_filter(filtered, size=(3, 3))
    for x_pixel, y_pixel, t, k in info["thermal"]["rows"]:
        x, y = int(x_pixel), int(y_pixel)
        require(
            peaks[y, x]
            and thermal[y, x] > 220
            and abs(y - (270 - (x - 142) * 0.93)) < 15,
            f"Missing CuCrZr marker at {t} K",
        )
        require(
            format(kelvin(x), ".3g") == t and format(conductivity(y), ".3g") == k,
            f"Thermal marker position at {t} K",
        )
        require(
            kelvin(x - 3) > 3.5 and kelvin(x + 3) < 60,
            "Outside stated measurement interval",
        )


def _compact(doc, rows):
    """Read the sideways typewritten digits. The embedded OCR here is unusable."""
    import pymupdf
    from scipy.ndimage import gaussian_filter

    pix = doc[108].get_pixmap(
        matrix=pymupdf.Matrix(3, 3).prerotate(90), colorspace=pymupdf.csGRAY
    )
    scan = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
    require(scan.shape == (1599, 2229), "Compact test table dimensions")
    # Character templates in order 0–9 then decimal point, sampled from
    # the same scan so no outside fonts or OCR models enter the check.
    centres = [
        (728, 384),
        (1440, 384),
        (1258, 839),
        (516, 384),
        (758, 384),
        (246, 384),
        (773, 384),
        (970, 429),
        (517, 1021),
        (231, 384),
        (744, 384),
    ]

    def glyph(x, y):
        a = gaussian_filter(
            np.maximum(214.0 - scan[y - 11 : y + 11, x - 7 : x + 8], 0), 0.75
        )
        require(np.linalg.norm(a) > 0, "Missing digit in fracture tests")
        return a / np.linalg.norm(a)

    templates = np.array([glyph(x, y) for x, y in centres])
    offsets = np.array(
        [
            np.roll(templates, (i, j), axis=(1, 2))
            for i in range(-2, 3)
            for j in range(-2, 3)
        ]
    )

    def digit(x, y):
        similarity = (offsets * glyph(x, y)).sum(axis=(2, 3)).max(axis=0)
        return "0123456789."[int(np.argmax(similarity))]

    ys = [384, 429, 474, 611, 656, 794, 839, 884, 1021, 1066, 1111]
    for i, (line, y) in enumerate(zip(rows, ys, strict=True)):
        t, *rest = line
        x0s = (
            246 - 15 * (len(t) - 1),
            517,
            729 + int(i >= 5),
            955,
            1213,
            1440,
            1637 if len(line[-1]) == 3 else 1652,
        )
        if i not in (0, 3, 5, 8):
            require(t == rows[i - 1][0], "Unexpected compact test group")
            t = ""
        for x, text in zip(x0s, [t, *rest], strict=True):
            recovered = "".join(digit(x + j * 15, y) for j in range(len(text)))
            require(recovered == text, f"Compact specimen row {i + 1}, x={x}")


def _kim(doc, controls):
    """Recover selected numerical facts and test the source's second rendering."""
    import io

    import pymupdf
    from PIL import Image

    require(
        len(doc) == 7 and "10.9714/psac.2024.26.2.024" in doc[0].get_text(),
        "Kim article",
    )
    treatment = doc[2].get_text(clip=pymupdf.Rect(21, 193, 290, 250)).split()
    require(
        treatment
        == [
            "Our",
            "work",
            "SA",
            "950℃(30",
            "min)",
            "SA+A",
            "950℃(30",
            "min)",
            "→",
            "500℃(120",
            "min)",
            "DA",
            "500℃(120",
            "min)",
        ],
        "Kim test schedule vs literature",
    )
    method = " ".join(doc[2].get_text().split())
    require(
        all(
            t in method for t in ("0.1 mm/min", "3회", "MINOS 250H", "77 K", "RDK-415D")
        ),
        "Kim apparatus",
    )
    steel = " ".join(doc[3].get_text().split())
    require("0.2% 오프셋" in steel and "1103 MPa" in steel, "316L proof convention")
    blocks = doc[3].get_text(clip=pymupdf.Rect(302, 504, 577, 676)).split()
    require(
        "*YS" in blocks and "*UTS" in blocks and blocks.count("[MPa]") == 2,
        "Kim column labels",
    )
    group = blocks.index("STS")
    for code in ("AB", "AB", "SA", "SA+A", "DA"):
        group = blocks.index("(" + code + ")", group)
        grade = "316L" if blocks[group - 1] == "316L" else "CuCr1Zr"
        require(blocks[group - 1] == grade, "Mechanical material")
        y, u = blocks[group + 6 : group + 8]
        extracted = [grade, code, blocks[group + 5], *y.split("±"), *u.split("±")]
        require(
            extracted in controls["strength"]["rows"], f"Kim tensile {grade} {code}"
        )
        group += 8

    thermal = doc[4].get_text(clip=pymupdf.Rect(300, 81, 572, 195)).split()
    start = thermal.index("[W/m∙K]") + 1
    codes = thermal[start : start + 4]
    require(codes == ["AB", "SA", "SA+A", "DA"], "Kim treatment order")
    cells = [v for v in thermal[start + 4 :] if not v.startswith("(")]
    require(len(cells) == 40 and cells[:2] == ["8", "-"], "No as-built 8 K value")
    entries = {
        (code, cells[j]): cells[j + i + 1]
        for j in range(0, len(cells), 5)
        for i, code in enumerate(codes)
    }
    require(
        {r[0] for r in controls["k"]["rows"]} == set(codes), "Missing Kim condition"
    )
    # Fig. 9 independently checks printed comparison points. The bar tops
    # can be located to two image pixels including the black border.
    require(32 in {x[0] for x in doc[4].get_images()}, "Missing Kim comparison")
    raster = np.asarray(
        Image.open(io.BytesIO(doc.extract_image(32)["image"])).convert("RGB"),
        dtype=float,
    )
    require(raster.shape == (477, 637, 3), "Fig. 9 dimensions")
    levels = _axis(
        [415, 344, 273, 202, 130, 59], [0, 100, 200, 300, 400, 500], tolerance=0.6
    )
    bars = {"20": 100, "40": 205, "77": 309, "111": 413, "293": 518}
    offsets = [0, 19, 37, 55]
    colors = [[0, 0, 0], [255, 0, 0], [0, 255, 0], [0, 0, 255]]
    for code, t, k in controls["k"]["rows"]:
        require(entries[code, t] == k, f"Kim Table 5 {code} {t}")
        if t in bars:
            i = codes.index(code)
            strip = raster[65:415, bars[t] + offsets[i]]
            y = 65 + np.flatnonzero(np.linalg.norm(strip - colors[i], axis=1) < 35)[0]
            require(abs(levels(y - 1) - float(k)) < 3, f"Fig. 9 bar {code} {t}")

    # Fig. 8 disagrees with the 293 K solution-annealed cell and the
    # corresponding bar in Fig. 9. Keep that temperature out of its recipe.
    chart = np.asarray(
        Image.open(io.BytesIO(doc.extract_image(31)["image"])).convert("RGB"),
        dtype=float,
    )
    red = np.linalg.norm(chart[180:213, 530:545] - [255, 0, 0], axis=2) < 80
    require(
        red.any()
        and float(entries["SA", "293"]) < 300
        and all((s, t) != ("SA", "293") for s, t, _ in controls["k"]["rows"]),
        "Review conflicting 293 K SA evidence",
    )


def _ono(doc, rows):
    """Read the strength fields in their printed row order and transpose to temperature."""
    import pymupdf

    method = " ".join(doc[0].get_text().split())
    for term in (
        "hot-forged after 1473 K",
        "1233 K for 3.6 ks",
        "water quenching",
        "993 K and 898 K for 28.8 ks",
        "6.25 mm in diameter and 35 mm in gauge length",
    ):
        require(term in method, f"Ono processing or specimen detail {term}")
    text = " ".join(doc[1].get_text(clip=pymupdf.Rect(40, 700, 298, 763)).split())
    require("Table 2 Tensile properties in INCONEL 718" in text, "Ono table")
    temps, stresses = text.split("Tensile properties ")[-1].split(
        "0.2% proof stress (MPa)"
    )
    proof, uts = stresses.split("Ultimate tensile strength (MPa)")
    grid = temps.split()
    require(grid[1::2] == ["K"] * 3, "Ono temperature units")
    extracted = list(
        map(list, zip(grid[::2], proof.split(), uts.split()[:3], strict=True))
    )
    require(rows == extracted, "Ono temperature and strength cells")


def _ono_2006(doc, rows, earlier):
    """Verify the lower panel, units, overlap and Japanese labels for tensile averages."""
    import pymupdf

    prep = "".join(doc[0].get_text().split())
    report = "".join(doc[1].get_text().split())
    require(
        "液体水素温度(20K)" in prep
        and "AMS5663" in prep
        and "第1表に両材料の各温度における引張特性（平均値）" in report
        and "平均結晶粒径が約25μm" in report
        and "1233Kでの溶体化処理" in report,
        "Ono 2006 test conditions and mean",
    )
    panel = doc[1].get_text(clip=pymupdf.Rect(295, 432, 557, 506))
    labels = [line.strip() for line in panel.strip().splitlines()]
    require(
        labels[:2] == ["INCONEL 718 (forging)", "Tensile properties"]
        and [s.replace(" ", "") for s in labels[2:6]] == ["4K", "20K", "77K", "293K"]
        and labels[6::5]
        == [
            "0. 2% proof stress (MPa)",
            "Tensile strength (MPa)",
            "Total elongation (%)",
            "Reduction of area (%)",
        ]
        and len(labels) == 26,
        "Ono 2006 lower panel and units",
    )
    results = [
        [labels[i + 2].split("K")[0].strip(), *labels[7 + i :: 5]] for i in range(4)
    ]
    require(
        [r[:3] for r in results if r[0] != "20"] == earlier,
        "Ono 2004/2006 shared temperature overlap",
    )
    require([results[1]] == rows, "Ono 2006 20 K forging column")


def _niu(doc, rows):
    """Match both 77 K wire cross sections and compare against the printed UTS/YS ratio."""
    import pymupdf

    heat = " ".join(doc[1].get_text(clip=pymupdf.Rect(20, 45, 305, 695)).split())
    for term in (
        "CCZL",
        "CCZS",
        "1000 °C for 2 hours",
        "425°C up to 4 h",
        "0.5 mm/min",
        "1.5 % strain",
    ):
        require(term in heat, f"Niu wire preparation and testing {term}")
    text = " ".join(doc[1].get_text(clip=pymupdf.Rect(319, 355, 589, 466)).split())
    require("E (GPa) YS (MPa) UTS (MPa) UTS /YS" in text, "Wire units")
    data = text.split("CuCrZr ")[-1].split()
    extracted = []
    for i in range(0, len(data), 7):
        size, temp, modulus, proof, ultimate, ratio, _ = data[i : i + 7]
        if temp != "77":
            continue
        code = {"6.7x11": "CCZL", "0.8x1.2": "CCZS"}[size]
        fields = [s.split("±") for s in (modulus, proof, ultimate)]
        require(
            abs(float(fields[2][0]) / float(fields[1][0]) - float(ratio)) < 0.005,
            "Wire strength ratio",
        )
        extracted.append([code, temp, *fields[0], *fields[1], *fields[2]])
    require(
        rows == extracted,
        "Niu cross section, temperature, modulus, strengths and errors",
    )


def verify(controls, raw: Path):
    import pymupdf

    def get(key):
        entry = controls["sources"].get(key) or controls["checks"][key]
        data = (raw / entry["filename"]).read_bytes()
        require(sha256(data).hexdigest() == entry["sha256"], f"Changed source {key}")
        return data

    def document(key):
        return pymupdf.open(stream=get(key), filetype="pdf")

    entry = controls["sources"]["lt-umezawa"]
    with pymupdf.open(raw / entry["filename"]) as doc, document("icmc") as slides:
        _umezawa(doc, entry["sha256"], controls["umezawa"], slides)
    from low_temperature_weiss import verify_weiss

    with document("lt-weiss") as doc:
        verify_weiss(doc, controls["weiss"])
    with document("lt-ono") as doc:
        _ono(doc, controls["ono"]["rows"])
    with document("lt-ono-2006") as doc:
        _ono_2006(doc, controls["ono_2006"]["rows"], controls["ono"]["rows"])
    with document("lt-niu") as doc:
        _niu(doc, controls["niu"]["rows"])
    with document("lt-han") as doc:
        _han(doc, get("han"), controls["han"]["rows"])
    for key in ("lt-tobler", "tobler"):
        with document(key) as doc:
            _tobler(doc, controls["tobler"]["rows"])
            _compact(doc, controls["fracture"]["rows"])
    with document("lt-kim") as doc:
        _kim(doc, controls["kim"])
    with document("lt-hust") as doc:
        _hust(doc, controls["hust"]["rows"])
    _ahmad(get("lt-ahmad"), controls["ahmad"]["rows"])
    with document("lt-weston") as doc:
        rows = controls["weston"]["rows"]
        require(
            ultrasonic(doc, [int(row[0]) for row in rows]) == [row[1:] for row in rows],
            "Elastic curves",
        )
    with document("vonka") as doc:
        from opensolids._profiles._cryo import SHEET

        estimates = sheet_estimates(doc, {k: s.temperatures for k, s in SHEET.items()})
        for key, values in estimates.items():
            require(
                tuple(map(float, values)) == SHEET[key].values, f"Sheet profile {key}"
            )
    print(
        "Verified original low-temperature tables, numerical cross-checks and chart readings"
    )
