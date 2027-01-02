"""Rebuild the nonirradiated CuCrZr fatigue cases from Risø-R-1528 (2005)."""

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
    / "src/opensolids/observations/_copper_fatigue/copper_fatigue.json"
)

# A1, printed p., treatment, hold per extreme (s), total, plastic and elastic
# strain amplitudes in percent and endpoint in cycles. No addition of components.
_STRAIN = (
    (
        22,
        "PA",
        0,
        "0.20 0.20 0.25 0.30 0.40 0.50 0.70",
        "0.018 0.013 0.043 0.077 0.133 0.239 0.412",
        "0.182 0.187 0.208 0.223 0.267 0.261 0.288",
        "39752 26581 24576 18944 6912 3920 1100",
    ),
    (
        22,
        "PA",
        10,
        "0.20 0.25 0.30 0.40 0.50 0.70 0.20 0.30 0.50 0.20 0.30 0.50",
        "0.013 0.044 0.082 0.151 0.248 0.418 0.016 0.075 0.239 0.016 0.073 0.252",
        "0.187 0.207 0.219 0.249 0.252 0.282 0.184 0.225 0.261 0.184 0.227 0.248",
        "23296 17644 8300 5376 3104 930 36704 6492 2560 33221 7624 2384",
    ),
    (
        23,
        "HT1",
        0,
        "0.20 0.30 0.40 0.50",
        "0.031 0.124 0.200 0.291",
        "0.169 0.176 0.200 0.209",
        "25216 12288 6016 4290",
    ),
    (
        23,
        "HT1",
        10,
        "0.20 0.30 0.40 0.40 0.50 0.50",
        "0.042 0.117 0.223 0.210 0.304 0.313",
        "0.158 0.183 0.177 0.190 0.196 0.187",
        "34304 11840 4288 4440 2560 4064",
    ),
    (
        23,
        "HT2",
        0,
        "0.20 0.30 0.40",
        "0.076 0.160 0.250",
        "0.124 0.140 1.150",
        "43390 16960 7616",
    ),
    (
        23,
        "HT2",
        10,
        "0.20 0.30 0.40",
        "0.086 0.169 0.264",
        "0.114 0.131 0.136",
        "26688 11008 5504",
    ),
)

# A2, printed p., treatment, T (K), hold per extreme (s), alternating
# stress (MPa), cycles. A plus sign is retained as a lower bound.
_LOAD = (
    (
        24,
        "PA",
        295,
        0,
        "293.5 310.5 322 333.5 362 362.5 365 367.5",
        "7420 1520 4200 2742 346 195 235 970",
    ),
    (
        24,
        "PA",
        295,
        10,
        "281.5 300 306.5 333 337.5 362 367.5 382.5 382.5 410 474.5",
        "4550 4450 2470 670 2180 150 40 20 20 159 7",
    ),
    (24, "PA", 295, 100, "347", "70"),
    (25, "PA", 573, 0, "214.5 252.5 272 290", "6000+ 7400 250 70"),
    (25, "PA", 573, 10, "257.5 283.5 326", "1020 58 6"),
    (25, "PA", 573, 100, "246.5 262.5 272.5", "380 110 60"),
    (
        25,
        "HT1",
        295,
        0,
        "199 244 259 290 290 300 300 300",
        "9500 1610 825 330 250 9 50 178",
    ),
    (25, "HT1", 295, 10, "202.5 226 226 246.5 279", "3800 1610 2360 240 132"),
    (25, "HT1", 295, 100, "232.5", "975"),
    (26, "HT1", 295, 100, "239 252.5 272.5 299", "650 250 79 9"),
    (26, "HT1", 573, 0, "160 171 184", "5130 1955 635"),
    (26, "HT1", 573, 10, "165 176.5 194.5", "770 330 35"),
    (26, "HT1", 573, 100, "163.5", "980"),
    (27, "HT2", 295, 0, "207.5 235 259 265 268 270 277", "2850 1050 130 278 75 240 36"),
    (
        27,
        "HT2",
        295,
        100,
        "177 180 187.5 187.5 203.5 227.5 247.5 257 261 271.5 271.5 272.5",
        "2400 1900 1820 3500 2500 520 190 25 23 11 13 50",
    ),
    (27, "HT2", 573, 0, "137 147 176 200", "13950 2775 208 48"),
    (27, "HT2", 573, 100, "140 168 179 189", "1580 80 24 4"),
)

URL = "https://backend.orbit.dtu.dk/ws/portalfiles/portal/7710886/ris_r_1528.pdf"
SOURCE = "singh05"
SHA = "6ba287ac587658c20b910297fe0c1127ae55b5154f16f2673a36ab0a5c2acce7"
_METHOD = "Risø-R-1528, §§2–3, Tables A1–A2, unirradiated CuCrZr only. Cylindrical coupons. Fully reversed, with any dwell applied at both extremes. The table gives no specimen IDs. Rows may repeat and are not established independent replicates."
_HISTORY = "Outokumpu Oyj. Solution anneal 1233 K for 3 h, water quench and prime age 733 K for 3 h."


def case_rows():
    for page, state, hold, total, plastic, elastic, life in _STRAIN:
        for a, p, e, n in zip(
            total.split(), plastic.split(), elastic.split(), life.split(), strict=True
        ):
            yield (
                "A1",
                page,
                state,
                295,
                hold,
                n,
                {
                    "strain_amplitude_pct": a,
                    "plastic_amplitude_pct_as_printed": p,
                    "elastic_amplitude_pct_as_printed": e,
                },
            )
    for page, state, t, hold, stress, life in _LOAD:
        for a, n in zip(stress.split(), life.split(), strict=True):
            yield "A2", page, state, t, hold, n, {"stress_amplitude_MPa": a}


def _cases(b):
    b.tables["sources"].append(
        {
            "source_id": SOURCE,
            "title": "Creep-Fatigue Deformation Behaviour of OFHC-Copper and CuCrZr Alloy with Different Heat Treatments and with and without Neutron Irradiation",
            "year": "2005",
            "publisher": "Risø National Laboratory",
            "doi": "",
            "url": URL,
            "accessed": "2027-01-01",
            "rights": "DTU Orbit general rights apply to the report. Numeric test facts only. No license to redistribute the document assumed.",
            "rights_url": URL,
            "sha256": SHA,
            "notes": _METHOD,
            "track": b.track,
        }
    )
    b.credits[SOURCE] = {
        "authors": "B. N. Singh, M. Li, J. F. Stubbins and B. S. Johansen",
        "doi": "",
        "license": "DTU Orbit general rights. Copyright retained by authors or rights holders.",
        "version": "Risø-R-1528(EN)",
        "license_url": URL,
        "changes": "Indexed numerical fatigue endpoints by control, stress or total strain amplitude, temperature, dwell and treatment. No report or figures bundled.",
    }
    for state, hours in (("PA", 0), ("HT1", 1), ("HT2", 4)):
        extra = (
            f" Additional vacuum anneal at 873 K for {hours} h and water quench."
            if hours
            else ""
        )
        b.condition(
            "singh05-cucrzr-" + state.lower(),
            "CuCrZr",
            "unspecified",
            "prime aged" + (f" + overaged {hours} h at 873 K" if hours else ""),
            "cylindrical fatigue specimen",
            _HISTORY + extra + " " + _METHOD,
        )
    counts = {}
    for table, page, state, t, hold, n, params in case_rows():
        cid = "singh05-cucrzr-" + state.lower()
        i = counts[page] = counts.get(page, 0) + 1
        loc = f"Table {table}, p. {page}, zero-dose CuCrZr row {i} on page"
        observed = not n.endswith("+")
        flags = [] if observed else ["right censored"]
        note = ""
        if table == "A1":
            mode = "strain"
            if abs(
                Decimal(params["strain_amplitude_pct"])
                - Decimal(params["plastic_amplitude_pct_as_printed"])
                - Decimal(params["elastic_amplitude_pct_as_printed"])
            ) > Decimal("0.001"):
                flags.append("component conflict")
                note = " Reported elastic and plastic components conflict with the total. Components are withheld from calculation. Only the independently printed total is used."
        else:
            mode = "load"
            if params["stress_amplitude_MPa"] == "382.5":
                flags.append("possible duplicate")
                note = " The table repeats this result on adjacent rows. Independence is unknown."
        load = dict(
            params,
            control=mode,
            ratio_kind="stress" if mode == "load" else "reported load",
            ratio="-1",
            case_id=f"{cid}-{table.lower()}-p{page}-{i:02d}",
            mode="fully reversed uniaxial cycling",
            endpoint="separation"
            if observed
            else "reported lower bound, termination unspecified",
            as_printed_count=n,
            hold_per_extreme_s=str(hold),
            hold_locations="tension and compression",
            nominal_loading_frequency_Hz="0.5",
            dose_dpa="0",
        )
        b.tables["loading"].append(
            {
                "source_id": SOURCE,
                "condition_id": cid,
                "locator": loc,
                "life_unit": "cycle",
                "event_observed": int(observed),
                "details_json": json.dumps(load, sort_keys=True),
            }
        )
        b.add(
            SOURCE,
            cid,
            "fatigue_life_cycles",
            n.rstrip("+"),
            "1",
            locator=loc,
            temp=str(t),
            temp_unit="K",
            method=mode + "_controlled_cyclic",
            statistic="individual row",
            n="1",
            history={
                "manufacturer": "Outokumpu Oyj",
                "heat_treatment": state,
                "dose_dpa": "0",
            },
            flags=flags,
            notes=_METHOD + note,
            steps=(
                "Read total strain or stress amplitude directly. Preserve original count and censoring.",
            ),
        )


def build():
    with localcontext(Context(prec=40)):
        b = ObservationRows("copper fatigue", {"1": ("1", 1)}, {})
        _cases(b)
        return canonical(b.result())


if __name__ == "__main__":
    from opensolids.observations._copper_fatigue import COPPER_FATIGUE_SHA256

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    raw = build()
    if sha256(raw).hexdigest() != COPPER_FATIGUE_SHA256:
        raise IntegrityError("Review copper fatigue pack")
    if args.write:
        PACK.write_bytes(raw)
    if raw != PACK.read_bytes():
        raise IntegrityError("Rebuild copper_fatigue.json")
    print(f"Verified {PACK.name} ({len(raw):,} bytes)")
