"""Cryogenic 316L. Weld centers, printed groups and proof definitions stay separate."""

from dataclasses import replace

from ._identity import cycle
from ._publication import CC_BY, CC_URL, Publication

BIDULSKY = Publication(
    "bidulsky20",
    "R. Bidulský et al. (2020). Case Study of the Tensile Fracture Investigation of Additive Manufactured Austenitic Stainless Steels Treated at Cryogenic Conditions. Materials 13, 3328.",
    "https://www.mdpi.com/1996-1944/13/15/3328",
    "10350bf03a999fddb96e292762becc15e756d3d5508e8d91b546a15aeff32fee",
    CC_BY,
    CC_URL,
    "10.3390/ma13153328",
)
WEEKS = Publication(
    "weeks22",
    "T. Weeks, N. Derimow & J. Benzing (2022). Tensile Tests at 77 K and 4 K on 316L Stainless Steel Welded Plates. NIST Technical Note 2229.",
    "https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2229.pdf",
    "3bbf76ba974b26029230c00cd0855b072fb0b7e454701172d8f63127ae3cd3d3",
    "NIST-authored federal publication. Numeric facts extracted with attribution. Third-party material excluded.",
    "https://www.nist.gov/open/license",
    "10.6028/NIST.TN.2229",
)


def _printed():
    fields = (
        ("sigma_y", "MPa"),
        ("sigma_uts", "MPa"),
        ("uniform_elongation", "%"),
        ("elongation", "%"),
        ("reduction_of_area", "%"),
    )
    # Table 3 in ascending Kelvin order, each mean followed by its own reported ±.
    for suffix, treatment, state, steps, rows in (
        (
            "ab",
            "as_built",
            "as-built",
            (),
            (
                (802, 23.5, 1246, 42.6, 35, 3.2, 36, 4.1, 16, 1.1),
                (726, 17.7, 1083, 36.2, 53, 7.4, 53, 7.9, 23, 3.4),
                (499, 12.1, 564, 15.4, 4, 2.7, 35, 3.4, 49, 2.1),
            ),
        ),
        (
            "sr",
            "stress_relieved",
            "stress relieved at 400 °C for 60 min",
            (
                cycle(
                    "stress relief",
                    400,
                    1,
                    details="TAV MiniJet HP 235, vacuum approaching 9 × 10⁻³ mbar. Cooling unspecified.",
                ),
            ),
            (
                (805, 32.4, 1200, 34.2, 27, 4.7, 28, 3.2, 15, 2.3),
                (730, 17.6, 1080, 29.3, 55, 6.4, 56, 8.5, 24, 3.1),
                (500, 31.2, 565, 19.4, 5, 3.1, 18, 6.2, 48, 4.5),
            ),
        ),
    ):
        c = BIDULSKY.condition(
            "316l-" + suffix,
            f"316L LPBF · {state} · Bidulský",
            "SS316L",
            "LPBF",
            treatment,
            state,
            steps=steps,
            manufacturer="EOS (gas-atomized feedstock)",
            composition="Supplier powder wt% C 0.009 Cr 18.20 Ni 13.98 Cu <0.005 Mn 1.68 Si 0.32 Mo 2.79 S <0.005 P 0.015 N 0.07 Fe balance (Table 1)",
            parameters=(
                ("baseplate_K", "353.15"),
                ("hatch_um", "90"),
                ("layer_um", "20"),
                ("machine", "EOSINT M270 Dual Mode"),
                ("power_W", "195"),
                ("speed_mm_s", "800"),
            ),
            form="tensile specimens",
            details="§2 and Table 2. ASTM E8M, MTS100 Landmark with cryostat and extensometer. At least three specimens per condition. Tensile axis not specified in text.",
            compatibility="One LPBF processing group in Table 3. No interpolation across tests or transfer between heat treatments. Offset and meaning of ± unspecified.",
        )
        yield (
            c,
            tuple(
                BIDULSKY.data(
                    c,
                    k,
                    tuple(r[2 * i] for r in rows),
                    u,
                    f"Table 3, p. 7, {state}",
                    "ASTM E8M static tension",
                    ts=(4.2, 77, 298),
                    statistic="reported group result",
                    uncertainties=tuple(r[2 * i + 1] for r in rows),
                    uncertainty_kind="reported ±, interpretation unspecified",
                    yield_definition="yield strength, offset unspecified"
                    if k == "sigma_y"
                    else "",
                )
                for i, (k, u) in enumerate(fields)
            ),
        )


# NIST Tables 4 and 5. Columns E [GPa], stress at 0.5% strain and
# tensile strength [MPa], elongation and reduction of area [%].
# Each group includes the printed Avg, which can differ from the mean
# reconstructed from the rounded specimen values.
_WELDS = (
    (
        (
            ("T5", 185, 659, 1126, 15.2, 9.9),
            ("T6", 188, 667, 1216, 18.1, 11.6),
            ("Avg", 187, 663, 1171, 16.7, 10.8),
        ),
        (
            ("T1", 195, 581, 1306, 30.5, 19.2),
            ("T2", 197, 579, 1289, 30.5, 21.3),
            ("T3", 184, 587, 1067, 19.5, 12.7),
            ("Avg", 192, 582, 1221, 26.8, 17.7),
        ),
    ),
    (
        (
            ("T4", 169, 634, 1422, 26.8, 16.9),
            ("T5", 191, 657, 1453, 31, 21.6),
            ("Avg", 180, 646, 1438, 28.9, 19.3),
        ),
        (
            ("T1", 169, 585, 1221, 29.9, 22.1),
            ("T2", 169, 579, 1218, 31.7, 27.5),
            ("T3", 180, 578, 1220, 33, 30.9),
            ("Avg", 173, 581, 1220, 31.5, 26.8),
        ),
    ),
    (
        (
            ("T4", 176, 627, 1103, 15.2, 13.1),
            ("T5", 178, 625, 1290, 21, 15.2),
            ("Avg", 177, 626, 1197, 18.1, 14.2),
        ),
        (
            ("T1", 185, 549, 1238, 36.4, 28.6),
            ("T2", 169, 542, 1251, 36.1, 29.2),
            ("T3", 164, 541, 1242, 28.1, 21.1),
            ("Avg", 173, 544, 1244, 33.5, 26.3),
        ),
    ),
    (
        (
            ("T4", 177, 651, 1517, 18.4, 21.1),
            ("T5", 155, 645, 1550, 31.2, 27.4),
            ("Avg", 166, 648, 1534, 24.8, 24.3),
        ),
        (
            ("T1", 162, 552, 1272, 34.2, 29.2),
            ("T2", 163, 568, 1288, 34, 29.7),
            ("T3", 163, 575, 1286, 36, 35.1),
            ("Avg", 163, 565, 1282, 34.7, 31.3),
        ),
    ),
)


def _welds():
    fields = (
        ("E", "GPa"),
        ("stress_at_005", "MPa"),
        ("sigma_uts", "MPa"),
        ("elongation", "%"),
        ("reduction_of_area", "%"),
    )
    for index, groups in enumerate(_WELDS):
        tag = f"W{index + 1}"
        cover = "GTAW" if tag == "W2" else "FCAW"
        passes = (1, 4, 3, 2)[index]
        procedure = (
            "manual GTAW throughout" if tag == "W2" else "GTAW root and FCAW cover"
        )
        c = WEEKS.condition(
            "316l-" + tag.lower(),
            f"316L weld {tag} · {procedure} · NIST",
            "SS316L",
            "welded",
            "unspecified",
            f"{procedure}, {tag}. Post-weld heat treatment unspecified.",
            form="weld center in plate, 25.4 mm test gauge",
            variant=tag,
            composition=f"Wire chemistry in Table 2, {tag}. Plate surface measurements in Appendix B.",
            orientation="weld center per Fig. 1",
            manufacturer=f"Anonymized vendor {tag}",
            parameters=(
                ("cover", cover),
                ("final_passes", str(passes)),
                ("interpass_degF", ("50–350", "50–300", "70–350", "50–350")[index]),
                ("root", "GTAW"),
                ("root_ferrite_pct", ("5.64", "4.00", "3.02", "8.04")[index]),
                ("cover_ferrite_pct", ("8.19", "4.25", "2.29", "9.83")[index]),
            ),
            details="Tables 1–3, Figs. 1–2. Ferrite based on 24 measurements per weld. ASTM E8-based displacement control, 0.076 mm/min, clip gages. Two specimens in liquid helium and three in liquid nitrogen. Post-test plastic elongation and reduction of area.",
            compatibility=f"Only weld {tag} from this vendor. §5.3 defines stress at 0.5% strain. Small sample, printed averages retained independently of rounded specimens. No base-metal or interface assignment.",
        )
        datasets = []
        for j, (k, u) in enumerate(fields, 1):
            table = "Table 4, p. 14" if j <= 3 else "Table 5, p. 15"
            d = WEEKS.data(
                c,
                k,
                tuple(g[-1][j] for g in groups),
                u,
                f"{table}, {tag}, Avg",
                "engineering tension, slack compensation"
                if j <= 3
                else "post-test plastic deformation at failure",
                ts=(4, 77),
                statistic="printed weld mean",
                yield_definition="stress at 0.5% strain (§5.3)"
                if k == "stress_at_005"
                else "",
            )
            evidence = tuple(
                tuple(
                    replace(
                        e[0],
                        statistic="individual specimen",
                        n=1,
                        original_value=str(row[j]),
                        specimen_id=tag + row[0],
                        locator=f"{table}, {tag}, {row[0]}",
                    )
                    for row in group[:-1]
                )
                for e, group in zip(d.evidence, groups, strict=True)
            )
            datasets.append(replace(d, evidence=evidence))
        yield c, tuple(datasets)


def entries():
    yield from _printed()
    for weld, datasets in _welds():
        yield weld, datasets
        yield from _fracture(weld)


_BENZING = Publication(
    "benzing23",
    "J. Benzing, N. Derimow, E. Lucon and T. Weeks (2023). Fracture Toughness Tests at 77 K and 4 K on 316L Stainless Steel Welded Plates. NIST Technical Note 2230 Update 1.",
    "https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2230-upd1.pdf",
    "27b4c11d0cbe17ee2bfd65544baa5353aead7d85d9a3165274c1d49b04dff181",
    WEEKS.rights,
    WEEKS.rights_url,
    "10.6028/NIST.TN.2230-upd1",
)


def _fracture(weld):
    # TN 2230 Update 1 pp. 6–9 and ref. 19 identify the same four welded plates.
    # The NQ orientation, specimen geometry and qualification filter are specific
    # to the fracture subset. Never substitute the JQ/JQc summaries in Table 18.
    from statistics import mean

    tag = weld.variant
    if tag == "W2":
        values = ((8, 228.13), (9, 243.67), (11, 238.23), (12, 224.73))
        loc = "Table 7, p. 17, W2, JIc column"
    elif tag == "W3":
        values = ((8, 213.77), (9, 189.07), (11, 168.93), (12, 232.10))
        loc = "Table 8, p. 18, W3, JIc column"
    else:
        return
    c = _BENZING.condition(
        f"316l-{tag.lower()}-nq",
        f"316L weld {tag} · NQ fracture · NIST",
        "SS316L",
        "welded",
        "as_welded",
        f"As-welded {tag}, NQ single-edge bend",
        form="weld center, Charpy-type SE(B), nominal 10 mm × 10 mm",
        orientation="NQ",
        manufacturer=weld.manufacturer,
        parameters=weld.parameters,
        variant=tag,
        composition=weld.composition,
        details="Tables 1–3 and Fig. 2. Crack advances from root towards cap. Precracked in liquid nitrogen, then side-grooved 20%. Same plate lots as NIST TN 2229. Test geometry, orientation and specimen IDs are fracture-specific.",
        compatibility="Arithmetic mean over qualified initiation specimens for this weld only. Only 8 of 43 tests qualified across the four welds, all at 77 K. This subset cannot estimate a full weld population. No conversion to K or use of provisional JQ and JQc.",
    )
    d = _BENZING.data(
        c,
        "J_Ic",
        mean(v for _, v in values),
        "kJ/m^2",
        loc,
        "ASTM E1820-21 quasi-static initiation, liquid nitrogen, NQ",
        ts=(77,),
        basis="derived",
        statistic="arithmetic mean, qualified specimens only",
        notes=c.compatibility,
    )
    e = d.evidence[0][0]
    evidence = tuple(
        replace(
            e,
            basis="measured",
            statistic="individual specimen",
            n=1,
            sampling_restriction="NIST initiation qualification subset only.",
            specimen_id=f"{tag}-F{j}",
            locator=f"{loc}, {tag}-F{j}",
            original_value=f"{v:.2f}",
        )
        for j, v in values
    )
    yield c, (replace(d, evidence=(evidence,)),)
