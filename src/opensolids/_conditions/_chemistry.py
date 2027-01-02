"""Chemistry for original records whose source label alone is not a composition.

Keys identify one publication and, where needed, the particular lot in that
publication. No alloy-name defaults. Ranges describe limits, never a lot assay.
"""

_SOURCE = {
    "lc-zheng": "p. 3, certified powder, wt% Cr 0.62, Zr 0.17, O 0.02, Fe, Si and P below 0.01, Cu balance",
    "lc-lehmhus": "Table 1, printed OES means (n=4), wt% Al 88.9, Si 10.661, Fe 0.118, Cu 0.0027, Mn 0.003, Mg 0.2769, Zn 0.0028, Ti 0.0238, Ni 0.0058, Pb 0, Sn 0, others 0.0132",
    "lt-han": "Nominal, 0.5 wt% Cr and 0.05 wt% Zr",
    "lt-umezawa": "Nominal mass%, Cr 0.3, Zr 0.1, Mg 0.05, Si 0.02, Cu balance",
    "lt-weiss": "Table 5, typical limits only. wt% Ni 50–55, Cr 17–21, Mo 2.8–3.3, Nb 4.75–5.50, Mn ≤0.35, Ti 0.65–1.15, Al 0.2–0.8, Co ≤1.0, Cu ≤0.3, C ≤0.08, Fe balance",
    "lt-weston": "Table 1, mill analysis, wt% Ni 53.73, Cr 18.49, Fe 17.62, Nb+Ta 5.17, Mo 2.98, Ti 1.01, Al 0.58, C 0.05, Mn 0.08, Si 0.17, S 0.007, Cu 0.04",
    "lt-hust": "Table 1, specimen, wt% Ni 54.57, Cr 18.06, Fe 17.08, Nb+Ta 5.12, Mo 3.18, Ti 0.85, Al 0.44, Mn 0.29, Si 0.24, Cu, C and S each below 0.1",
    "ni-718-waam": "Table 1, WAAM wire, wt% Ni 52.30, Cr 18.81, Nb+Ta 5.33, Mo 3.20, Ti 0.96, Al 0.53, Co 0.35, Mn 0.15, Fe balance",
    "ni-718-surface": "Table 1, starting powder, wt% Cr 19.19, Mo 3.07, Nb 5.25, Al 0.64, C 0.04, Mn 0.14, Ni 52.37, S 0.001, P 0.003, Co 0.04, Ti 0.93, Si 0.15, Fe balance. O 140 ppm, N 50 ppm",
    "gc-cortis": "Table 2, powder limits, wt% Cr 3.10–3.40, Nb 2.70–3.00, Al, Fe and Si each ≤0.01, O ≤0.05, Cu balance",
    "dur-palleda": "Table 1, EBM nominal powder, mass% Ni 52.59, Cr 19.3, Nb 4.89, Mo 3.04, Ti 1.07, Al 0.54, Co 0.01, Cu 0.04, C 0.03, Si 0.05, Mn 0.17, Fe balance. O 142 ppm",
}

# Kreitcberg et al. Distinguish the tested alloy from its powder and the specification.
_PRINTED = {
    "1": "Table 1, printed Alloy 1, wt% Cr 21.15, Mo 9.8, Nb 3.68, Fe 4.28, Ti 0.19, Al 0.21, C 0.024, Si 0.07, S <0.001, Ni balance. O unreported",
    "2": "Table 1, printed Alloy 2, wt% Cr 21.89, Mo 9.93, Nb 3.79, Fe 0.97, Ti 0.12, Al 0.13, C 0.035, Si 0.03, S <0.001, Ni balance. O unreported",
}

# Mahtabi Table I. The identity link is inferred from the order and route,
# so preserve the uncertainty in the chemistry itself as well as the notes.
_BUILDS = {
    "1": ("3.29", "2.95", "0.050", "0.022", "0.007"),
    "2": ("3.25", "2.89", "0.048", "0.021", "0.007"),
    "3": ("3.31", "3.08", "0.048", "0.020", "0.004"),
    "4": ("3.23", "2.86", "0.041", "0.024", "0.005"),
    "5": ("3.22", "2.82", "0.042", "0.039", "0.009"),
    "6": ("3.20", "2.77", "0.041", "0.034", "0.009"),
    "7": ("3.16", "2.75", "0.026", "0.011", "0.003"),
    "8": ("3.22", "2.92", "0.043", "0.027", "0.006"),
    "9": ("6.48", "5.77", "0.004", "0.006", "0.002"),
    "10": ("6.52", "5.61", "0.023", "0.031", "0.004"),
    "11": ("3.13", "2.9", "0.040", "0.032", "0.004"),
    "12": ("3.30", "2.9", "0.053", "0.035", "0.003"),
}


def reported_composition(info):
    if info.composition:
        return info.composition
    if not info.sources:
        return ""
    source = info.sources[0].removeprefix("curated-public-src:")
    if source == "lt-kim":
        return {
            "CuCrZr": "Table 3, CW106C powder specification, % Cr 0.50–1.20, Zr 0.03–0.30, Fe ≤0.08, Si ≤0.10, Cu balance. Lot assay unavailable",
            "SS316L": "Table 2, powder as reported by authors, % Cr 16.9, Ni 11.8, Mo 2.4, Mn 0.91, Si 0.6, P 0.02, C 0.02, S 0.01, Fe balance",
        }[info.alloy]
    if source == "gc-mahtabi":
        build = info.id.removeprefix("obs:gc-mahtabi-s")
        cr, nb, al, si, fe = _BUILDS[build]
        return f"Table I, inferred link to build {build}, wt% Cr {cr}, Nb {nb}, Al {al}, Si {si}, Fe {fe}, Cu balance"
    if source == "ni-625-fe":
        return _PRINTED[info.id.removeprefix("ref:in625-lpbf-powder-").split("-")[0]]
    if source == "ni-nist-2588" and info.id.startswith("obs:ni-625-b2-"):
        return "NIST AMB2022-04 §2.2 Table 1, vendor powder M341901 (B2), mass% Cr 20.86, Fe 0.62, Mo 9.03, Nb 3.95, Co 0.17, Ti 0.35, Al 0.31, Si 0.07, Mn 0.04, P <0.010, Ta <0.01, C 0.01, S <0.005, O 0.022, N 0.008, Ni balance"
    if source in {"vonka-a", "vonka-h", "vonka-x"}:
        return "Sheet, 0.71% Cr and 0.23% Zr"
    return _SOURCE.get(source, "")
