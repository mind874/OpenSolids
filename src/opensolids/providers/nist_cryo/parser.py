"""Decode the reviewed NIST Cryogenic Material Properties table layouts.

Never choose a column by width, invent missing coefficients, or pool RRRs.
The mapper separately checks the complete transcription against a pinned edition.
"""

from __future__ import annotations

import math
import re
from collections import defaultdict
from decimal import Context, Decimal, localcontext
from html import escape, unescape
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from ..._numeric import decimal_float

_SI = {"k": "W/(m*K)", "cp": "J/(kg*K)", "E": "Pa", "eps_th": "1", "alpha": "1/K"}
_HEADERS = {
    "thermal conductivity": "k",
    "specific heat": "cp",
    "specific heat 1": "cp",
    "specific heat 2": "cp",
    "young's modulus": "E",
    "linear expansion": "eps_th",
    "expansion coefficient": "alpha",
}
_NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?"
_ERROR = "curve fit % error relative to data"
_LOG = "log10y=a+b(log10t)" + "".join(
    f"+{letter}(log10t){i}" for i, letter in enumerate("cdefghi", 2)
)
_RATIONAL = "log10k=(a+ct0.5+et+gt1.5+it2)/(1+bt0.5+dt+ft1.5+ht2)"
_POLY = "y=a+bt+ct2+dt3+et4>t>tlowy=ft<tlow"


class _SourceMarkup(HTMLParser):
    """Keep source text and table boundaries. Ignore comments and inert markup."""

    _INERT = frozenset(("script", "style", "template", "title", "noscript", "textarea"))

    def __init__(self):
        super().__init__()
        self.parts = []
        self.inert = []

    def handle_starttag(self, tag, attrs):
        if tag in self._INERT:
            self.inert.append(tag)
        elif not self.inert:
            if tag in {"h1", "h2", "table", "tr", "th", "td"} and any(
                k == "hidden" or (k == "aria-hidden" and v == "true") for k, v in attrs
            ):
                raise ValueError("Hidden NIST source field")
            # Keep only the table role. A heading quoted in a tag attribute
            # cannot identify the material on the page.
            classes = [v for k, v in attrs if k == "class"] if tag == "table" else []
            if len(classes) > 1:
                raise ValueError("Ambiguous NIST table role")
            role = escape(classes[0] or "") if classes else ""
            self.parts.append(
                f'<table class="{role}">' if tag == "table" else f"<{tag}>"
            )

    def handle_endtag(self, tag):
        if self.inert:
            if tag == self.inert[-1]:
                self.inert.pop()
        else:
            self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.inert:
            self.parts.append(escape(data, quote=False))


def _text(html: str) -> str:
    plain = unescape(re.sub(r"<[!/?a-zA-Z][^>]*>", " ", html))
    return " ".join(plain.replace("−", "-").split())


def parse_material_links(index_html: str, base_url: str) -> list[str]:
    """List same-origin material links for discovery, never for automatic import."""
    hrefs = re.findall(r"""href\s*=\s*['"]([^'"]+)['"]""", index_html, re.IGNORECASE)
    base = urlsplit(base_url)
    links = set()
    for href in hrefs:
        url = urljoin(base_url, unescape(href))
        parsed = urlsplit(url)
        path = parsed.path.lower()
        if (
            (parsed.scheme, parsed.netloc) == (base.scheme, base.netloc)
            and path.startswith("/cryogenics/materials/")
            and path.endswith((".htm", ".html"))
            and not path.endswith("materialproperties.htm")
        ):
            links.add(url)
    return sorted(links)


def _number(cell: str) -> str:
    if not re.fullmatch(_NUMBER, cell) or not math.isfinite(float(cell)):
        raise ValueError(f"Invalid NIST numeric cell {cell!r}")
    return cell


def _kelvin(text: str) -> int | float:
    token = _number(text.removesuffix("K").strip())
    value = decimal_float(token, "NIST temperature")
    if value < 0:
        raise ValueError(f"Negative Kelvin temperature {value}")
    return int(value) if value.is_integer() else value


def _range(text: str) -> list:
    match = re.fullmatch(rf"({_NUMBER})\s*(?:to|[-–—])\s*({_NUMBER})\s*K?", text)
    if not match:
        raise ValueError(f"Invalid NIST temperature interval {text!r}")
    limits = [_kelvin(t) for t in match.groups()]
    if limits[0] >= limits[1]:
        raise ValueError(f"Unordered NIST temperature interval {text!r}")
    return limits


def _source_unit(key: str, raw: str) -> str:
    unit = raw.removeprefix("units:").replace(" ", "").replace("×", "x")
    if key in {"k", "cp"} and unit.replace("-", "*") == _SI[key]:
        return _SI[key]
    if key == "E" and unit in {"GPa", "Pa"}:
        return unit
    if key == "eps_th" and re.fullmatch(
        r"\[\(L-L293\)/L293\]x10\^?5(?:unitless,eg\.m/m)?", unit
    ):
        return "1e-5"
    if key == "alpha" and unit in {"10-6/K", "10^-6/K"}:
        return "ppm/K"
    raise ValueError(f"Unsupported NIST {key} unit or reference {raw!r}")


def _column(header: str, cells: dict, equation: str, table: int, column: int) -> dict:
    rrr = re.fullmatch(r"thermal conductivity\s*rrr\s*=\s*(\d+)", header.lower())
    key = "k" if rrr else _HEADERS.get(header.lower())
    if key is None:
        raise ValueError(f"Unsupported NIST column {header!r}")

    values = cells.copy()
    fit = {
        "table": table,
        "column": column,
        "property": key,
        "unit": _source_unit(key, values.pop("units")),
        "fit_error_pct": values.pop(_ERROR),
    }
    if rrr:
        fit.update(
            rrr=int(rrr[1]),
            data_K=None,
            equation_K=[
                _kelvin(values.pop("low range")),
                _kelvin(values.pop("high range")),
            ],
            formula="sqrt_rational_log10",
        )
        expected = _RATIONAL
    else:
        fit.update(
            data_K=_range(values.pop("data range")),
            equation_K=_range(values.pop("equation range")),
        )
        if key in {"eps_th", "E"}:
            expected = _POLY
            threshold, plateau = values.pop("tlow"), values.pop("f>")
            if key == "eps_th":
                fit.update(
                    below_K=_kelvin(threshold),
                    constant=_number(plateau),
                    reference_K=293,
                    formula="plateau_polynomial",
                )
            else:
                if (threshold, plateau) != (".", "."):
                    raise ValueError("Unexpected NIST modulus plateau")
                fit["formula"] = "polynomial"
        else:
            expected = _LOG
            fit["formula"] = "log10_polynomial"
    if expected != equation:
        raise ValueError(f"Unrecognized NIST equation for {header}")

    letters = "abcde" if key in {"E", "eps_th"} else "abcdefghi"
    if key == "alpha":
        # The two trailing cells are explicitly unused in the TRC edition.
        if values.pop("h") != "---" or values.pop("i") != "---":
            raise ValueError("Unexpected NIST expansion coefficient order")
        letters = "abcdefg"
    fit["coefficients"] = [_number(values.pop(letter)) for letter in letters]
    if values or not fit["fit_error_pct"]:
        raise ValueError(f"Unexpected NIST table structure for {header}")
    return fit


def _tables(html: str) -> list[dict]:
    tables = []
    for attrs, body in re.findall(r"(?is)<table\b([^>]*)>(.*?)</table>", html):
        kind = re.search(
            r"""class\s*=\s*['"](properties|equation)['"]""", attrs, re.IGNORECASE
        )
        if kind:
            tables.append((kind[1].lower(), body))

    fits = []
    for i in range(0, len(tables), 2):
        if [k for k, _ in tables[i : i + 2]] != ["properties", "equation"]:
            raise ValueError("NIST property table requires an accompanying equation")
        equation = _text(tables[i + 1][1]).replace(" ", "").replace("^", "").lower()
        equation = equation.partition("solvesas")[0].rsplit(":", 1)[-1]
        rows = [
            [
                _text(cell)
                for cell in re.findall(r"(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>", row)
            ]
            for row in re.findall(r"(?is)<tr\b[^>]*>(.*?)</tr>", tables[i][1])
        ]
        if not rows or len(rows[0]) < 2 or any(len(r) != len(rows[0]) for r in rows):
            raise ValueError("Incomplete NIST table")
        columns = {}
        for label, *cells in rows[1:]:
            label = (
                label.lower()
                .lstrip(". ")
                .removesuffix("(k)")
                .strip()
                .replace("t low", "tlow")
            )
            if label in columns:
                raise ValueError(f"Duplicate NIST row {label!r}")
            columns[label] = cells
        for j, header in enumerate(rows[0][1:]):
            try:
                fit = _column(
                    header,
                    {k: v[j] for k, v in columns.items()},
                    equation,
                    i // 2 + 1,
                    j + 1,
                )
            except KeyError as exc:
                raise ValueError(f"Missing NIST row {exc} for {header}") from exc
            fits.append(fit)
    return fits


def _supported(fit: dict) -> tuple[float, float]:
    lo, hi = fit["equation_K"]
    if fit["data_K"] is not None:
        lo, hi = max(lo, fit["data_K"][0]), min(hi, fit["data_K"][1])
    if not 0 < lo < hi:
        raise ValueError(f"No supported NIST interval for {fit['property']}")
    return lo, hi


def _join(split: float, lower: dict, upper: dict) -> dict:
    return {
        "type": "piecewise",
        "branches": [
            {"condition": {"kind": "lt", "upper": split}, "model": lower},
            {"condition": {"kind": "ge", "lower": split}, "model": upper},
        ],
    }


def _model(fit: dict) -> dict:
    # A caller's decimal context must never round a checked transcription
    # during unit conversion, including the raw plateau constant.
    with localcontext(Context(prec=50)):
        return _model_in_si(fit)


def _model_in_si(fit: dict) -> dict:
    coeffs = [Decimal(c) for c in fit["coefficients"]]
    if fit["unit"] == "ppm/K":
        # log10(alpha / K^-1) = log10(alpha / (ppm/K)) - 6
        coeffs[0] -= 6
    elif fit["unit"] == "GPa":
        coeffs = [c * Decimal("1e9") for c in coeffs]
    elif fit["unit"] == "1e-5":
        coeffs = [c * Decimal("1e-5") for c in coeffs]
    kind = {
        "plateau_polynomial": "polynomial",
        "polynomial": "polynomial",
        "log10_polynomial": "log_polynomial",
        "sqrt_rational_log10": "sqrt_rational_log10",
    }[fit["formula"]]
    model = {"type": kind, "coefficients": [float(c) for c in coeffs]}
    if fit["formula"] != "plateau_polynomial":
        return model
    lo, hi = _supported(fit)
    split = fit["below_K"]
    if not lo < split < hi:
        raise ValueError("Invalid NIST plateau boundary")
    constant = float(Decimal(fit["constant"]) * Decimal("1e-5"))
    return _join(split, {"type": "polynomial", "coefficients": [constant]}, model)


def _curve(key: str, fits: list[dict]) -> dict:
    fits = sorted(fits, key=_supported)
    lo, hi = _supported(fits[0])
    model = _model(fits[0])
    metadata = {
        "data_origin": "published_fit",
        "source_fits": fits,
        "domain_basis": "equation_intersect_data"
        if fits[0]["data_K"]
        else "published_low_high",
    }
    if len(fits) > 1:
        if (
            len(fits) != 2
            or key not in {"E", "cp"}
            or hi != _supported(fits[1])[0]
            or fits[0]["unit"] != fits[1]["unit"]
            or fits[0]["equation_K"][1] != fits[1]["equation_K"][0]
        ):
            raise ValueError(f"Ambiguous NIST branches for {key}")
        model = _join(hi, model, _model(fits[1]))
        _, hi = _supported(fits[1])
    if model["type"] == "piecewise":
        metadata["boundary_owner"] = "upper"
    curve = {
        "units": _SI[key],
        "model": model,
        "valid_T_min": lo,
        "valid_T_max": hi,
        "recommended_T_min": lo,
        "recommended_T_max": hi,
        "metadata": metadata,
    }
    if key == "eps_th":
        curve["reference_temperature"] = fits[0]["reference_K"]
        metadata["reference_note"] = "Raw fit retained including its residual at 293 K."
    if "rrr" in fits[0]:
        metadata["rrr_value"] = fits[0]["rrr"]
    return curve


def properties_from_fits(fits: list[dict]) -> dict:
    grouped = defaultdict(list)
    for fit in fits:
        grouped[fit["property"]].append(fit)
    return {key: _curve(key, rows) for key, rows in grouped.items()}


def _sections(html: str) -> dict:
    """Read simple numbered-coefficient sections for inspection only."""
    properties = {}
    for title, body in re.findall(
        r"(?is)<h2\b[^>]*>(.*?)</h2>(.*?)(?=<h2|</body>)", html
    ):
        key = _HEADERS.get(_text(title).lower())
        if key not in {"k", "cp", "E"} or key in properties:
            raise ValueError(f"Unsupported or duplicate NIST section {title!r}")
        fields = [_text(p) for p in re.findall(r"(?is)<p\b[^>]*>(.*?)</p>", body)]
        if len(fields) < 4:
            raise ValueError("Incomplete NIST section")
        log = key != "E"
        expected = "log10(y)=a0+a1*log10(T)+a2*(log10(T))^2" if log else "y=a0+a1*T"
        if fields[0].replace(" ", "") != "Equation:" + expected or len(fields) != (
            6 if log else 5
        ):
            raise ValueError("Unrecognized numbered-coefficient equation")
        coeffs = []
        for i, cell in enumerate(fields[1:-2]):
            lhs, _, rhs = cell.partition("=")
            if lhs.strip() != f"a{i}":
                raise ValueError("Missing or reordered coefficient")
            coeffs.append(float(_number(rhs.strip())))
        label, _, limits = fields[-2].partition(":")
        if label not in {"Data range", "Equation range"}:
            raise ValueError("Missing NIST section range")
        lo, hi = _range(limits.strip())
        if _source_unit(key, fields[-1].removeprefix("Units:").strip()) != _SI[key]:
            raise ValueError("Expected SI section units")
        properties[key] = {
            "units": _SI[key],
            "valid_T_min": lo,
            "valid_T_max": hi,
            "model": {
                "type": "log_polynomial" if log else "polynomial",
                "coefficients": coeffs,
            },
        }
    return properties


def parse_material_page(page_html: str, url: str) -> dict:
    markup = _SourceMarkup()
    markup.feed(page_html)
    markup.close()
    page_html = "".join(markup.parts)
    if markup.inert or page_html.count("<h1>") != 1 or page_html.count("</h1>") != 1:
        raise ValueError("Expected exactly one NIST material heading")
    title = re.search(r"(?s)<h1>(.*?)</h1>", page_html)
    if not title:
        raise ValueError("Malformed NIST material heading")
    name = _text(title[1]).removeprefix("Material Properties:").strip()
    if not name:
        raise ValueError("Empty NIST material heading")
    fits = _tables(page_html)
    ordinary = [fit for fit in fits if "rrr" not in fit]
    properties = properties_from_fits(ordinary) if fits else _sections(page_html)
    variants = {}
    for fit in fits:
        if "rrr" in fit:
            if fit["rrr"] in variants:
                raise ValueError("Duplicate NIST RRR variant")
            variants[fit["rrr"]] = properties_from_fits([fit])
    if not properties and not variants:
        raise ValueError("No NIST property tables or supported sections")
    revisions = re.findall(r"(?i)\brevised\s+(\S+)", _text(page_html))
    if len(revisions) > 1:
        raise ValueError("Ambiguous NIST revision")
    return {
        "name": name,
        "url": url,
        "fits": fits,
        "properties": properties,
        "variants": variants,
        "revision": revisions[0] if revisions else None,
    }
