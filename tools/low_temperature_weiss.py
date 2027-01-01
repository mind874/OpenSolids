"""Read only the printed Inconel 718 traces of Weiss et al. (2024), Figs. 7–10."""

from __future__ import annotations

import numpy as np
from low_temperature_sources import _axis, require


def _ticks(row, start, stop):
    """Intensity-weighted centres of major tick marks outside the trace field."""
    from scipy.ndimage import find_objects, label

    ink = 1 - row[start:stop].astype(float) / 255
    return [
        start + np.average(np.arange(s.start, s.stop), weights=ink[s])
        for (s,) in find_objects(label(ink > 0.30)[0])
    ]


def _axes(panel, rgb):
    # Tick rows are chosen beyond the minor ticks. The vertical axis in
    # Fig. 8b uses logarithms as well, even though the labels advance by 0.2 MS/m.
    gray = rgb[:, :, 1]
    if panel == 7:
        x, y = _ticks(gray[360], 500, 894)[:3], _ticks(gray[:, 506], 70, 368)
        X, Y = [1, 10, 100], [10, 1, 0.1]
    elif panel == 8:
        x, y = _ticks(gray[350], 540, 924)[:3], _ticks(gray[:, 546], 69, 358)
        X, Y = [1, 10, 100], [1.4e6, 1.2e6, 1e6, 8e5, 6e5]
    elif panel == 9:
        x, y = _ticks(gray[363], 99, 465), _ticks(gray[:, 98], 72, 364)
        X, Y = list(range(0, 301, 50)), list(range(0, -5001, -1000))
    else:
        x, y = _ticks(gray[360], 99, 493)[:3], _ticks(gray[:, 106], 64, 368)
        X, Y = [2, 10, 100], [1, 0.1, 0.01, 0.001, 0.0001, 0.00001]
    return tuple(
        _axis(ticks, labels, log=panel != 9, tolerance=0.36)
        for ticks, labels in ((x, X), (y, Y))
    )


def _markers(panel, rgb):
    """Estimate centres with a filled disk, rejecting lines and hollow markers."""
    from scipy.ndimage import correlate, gaussian_filter, maximum_filter

    r, g, b = rgb.astype(float).transpose(2, 0, 1)
    blue = np.maximum(b - np.maximum(r, g), 0) / 255
    if panel == 7:
        # Fig. 7b. Reject the legend and the merged cluster at the right.
        blue[238:, 665:] = 0
        xlo, xhi, radius, count = 550, 837, 3.2, 22
    else:
        # Fig. 10a. The final high-temperature points run together.
        blue[255:] = 0
        xlo, xhi, radius, count = 115, 439, 3.53, 37
    i = np.arange(-5, 6)
    disk = gaussian_filter((np.hypot(i[:, None], i) <= radius).astype(float), 0.6)
    score = correlate(blue, disk)
    ys, xs = np.where(
        (score == maximum_filter(score, size=5)) & (score > 0.78 * disk.sum())
    )
    marks = sorted((x, y) for x, y in zip(xs, ys, strict=True) if xlo < x < xhi)
    require(len(marks) == count, f"Fig. {panel} isolated disks, {len(marks)}")
    temp, value = _axes(panel, rgb)

    def shift(a, c, b):
        # Subpixel refinement at the peak of the disk response.
        require(c > a and c > b, "Ambiguous disk centre")
        return 0.5 * (a - b) / (a + b - 2 * c)

    rows = []
    for x, y in marks:
        xx = x + shift(*score[y, x - 1 : x + 2])
        yy = y + shift(*score[y - 1 : y + 2, x])
        rows.append([f"{temp(xx):.3g}", f"{value(yy):.3g}"])
    return rows


def _curves(panel, rgb):
    """Sample colour-coded traces on a reading grid. Coordinates are in K."""
    temp, value = _axes(panel, rgb)
    electrical = panel == 8
    grid = (
        (
            4,
            6,
            8,
            10,
            15,
            20,
            30,
            40,
            60,
            77,
            90,
            110,
            130,
            150,
            175,
            200,
            225,
            250,
            275,
            295,
        )
        if electrical
        else (
            4,
            10,
            20,
            40,
            60,
            77,
            90,
            110,
            130,
            150,
            170,
            190,
            210,
            230,
            250,
            270,
            280,
            290,
            300,
        )
    )
    # Separate purple x from blue z. In Fig. 9a the z direction is obscured
    # over part of the trace. Do not calculate a directional average.
    r, g, b = rgb.astype(float).transpose(2, 0, 1)
    x_ink = np.maximum(r - g, 0)
    z_ink = np.maximum(b - r - x_ink, 0)
    if electrical:
        x_ink[:148] = x_ink[200:] = z_ink[:148] = z_ink[200:] = 0
    else:
        x_ink[(b < 190) | (r > b - 25)] = 0
        z_ink[(b < 190) | (r > b - 25) | (g > r + 20)] = 0
        x_ink[225:] = z_ink[225:] = 0
    pixels = np.arange(r.shape[1])
    rows = []

    def ordinate(ink, x):
        col = ink[:, x]
        y = np.flatnonzero(col > 15)
        require(
            1 <= len(y) <= 8 and y[-1] - y[0] <= 7, f"Fig. {panel} trace at x={x}: {y}"
        )
        return np.average(y, weights=col[y])

    for t in grid:
        x = np.interp(t, temp(pixels), pixels)
        vals = []
        for ink in (x_ink, z_ink) if electrical or t <= 90 else (x_ink,):
            left = int(x)
            Y = np.interp(
                x, [left, left + 1], [ordinate(ink, left), ordinate(ink, left + 1)]
            )
            v = value(Y)
            if electrical:
                vals.append(str(round(float(v) / 1000) * 1000))
            elif t == 290:
                require(abs(v) < 35, "Fig. 9a zero")
                vals.append("0")
            else:
                vals.append(str(round(float(v) / 10) * 10))
        rows.append([str(t), *vals])
    return rows


def verify_weiss(doc, controls):
    """Recalibrate each panel extracted from the unmodified KIT repository copy."""
    import pymupdf

    text = " ".join(" ".join(p.get_text() for p in doc[1:]).split())
    for term in (
        "Creative Commons Attribution 4.0",
        "980 °C for 1h",
        "720°C for 8h",
        "55°C/h to 620°C",
        "30 ppm",
        "about 4 K",
        "Inconel 718 (SLM)",
    ):
        require(term in text, f"Weiss text: {term}")
    for panel, (key, shape) in enumerate(
        (
            ("k", (437, 1346)),
            ("electrical", (426, 1370)),
            ("strain", (432, 1095)),
            ("cp", (437, 1105)),
        ),
        7,
    ):
        images = doc[6 + (panel - 7) // 2].get_images()
        pix = pymupdf.Pixmap(doc, images[(panel - 7) % 2][0])
        require((pix.height, pix.width, pix.n) == (*shape, 3), "Weiss panel size")
        rgb = np.frombuffer(pix.samples, dtype=np.uint8).reshape(*shape, 3)
        if panel in (7, 10):
            rows = _markers(panel, rgb)
        else:
            # Legend in Fig. 8b explicitly associates violet and blue with
            # x and z. Fig. 9a pairs them left-to-right against x/z.
            violet, blue = (
                ((84, 590), (104, 590)) if panel == 8 else ((352, 300), (352, 335))
            )
            require(
                90 < rgb[violet][0] < 150
                and rgb[blue][0] < 25
                and all(rgb[ij][2] > 200 and rgb[ij][1] < 50 for ij in (violet, blue)),
                "Weiss x/z colours",
            )
            rows = _curves(panel, rgb)
        require(rows == controls[key], f"Weiss Fig. {panel} calibration")
