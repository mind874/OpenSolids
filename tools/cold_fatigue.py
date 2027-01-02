"""Rebuild the two forging studies. See verify_studies.py for independent figure checks."""

from __future__ import annotations

import argparse
import json
from hashlib import sha256
from pathlib import Path

from opensolids.observations._builder import ObservationRows
from opensolids.observations._storage import IntegrityError, canonical

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "src/opensolids/observations/_cold_fatigue/cold_fatigue.json"

# Temperature, amplitude (MPa), cycle count, plotted endpoint. The two
# captioned tests take precedence over approximate points at the same location.
# Chart values are readings, rounded to at most three significant digits.
_FIG3 = (
    (4, 816, 22600, ""),
    (4, 732, 109000, ""),
    (4, 634, 589000, ""),
    (4, 550, 3210000, ""),
    (4, 504, 8452770, "Fig. 6, p. 344"),
    (77, 768, 33800, ""),
    (77, 597, 45000, ""),
    (77, 637, 54500, ""),
    (77, 478, 172000, ""),
    (77, 551, 172000, ""),
    (77, 500, 1670000, ""),
    (77, 427, 2883070, "Fig. 4, p. 344"),
    (77, 455, 4950000, ""),
    (293, 500, 42200, ""),
    (293, 399, 382000, ""),
    (293, 371, 1770000, ""),
    (293, 341, 12900000, "runout"),
)
# Only the downward-pointing triangles on the 2006 scan. Do not re-count
# overlapping points on the 2004 curves or infer one frequency per symbol.
_FIG4 = (
    (20, 751, 32300, ""),
    (20, 677, 72200, ""),
    (20, 551, 222000, ""),
    (20, 578, 306000, ""),
    (20, 628, 362000, ""),
    (20, 541, 579000, ""),
    (20, 499, 2660000, ""),
    (20, 526, 3050000, ""),
)


def _study(b, later, source):
    sid = "ono06-hcf" if later else "ono04-hcf"
    cid = sid + "-718"
    version = (
        "Aeronautical and Space Sciences Japan 54(632), 259–265, §§2–4.2, Fig. 4"
        if later
        else "Materials Transactions 45(2), 342–345, §2, Figs. 3–7"
    )
    note = (
        "Only 20 K. Frequency 4 or 5 Hz, unresolved by point. Excludes temperatures common with the 2004 plot. No mapping to the earlier specimens."
        if later
        else "Frequency 4 Hz at 4 K, 10 Hz at 77 and 293 K. The 2006 paper states 30 Hz at 293 K. Do not merge the room-temperature series. The rightmost 293 K triangle has a runout arrow."
    )
    changes = (
        "Read individual endpoints and the conditions of axial sinusoidal high-cycle tests. No source figures or fitted lines distributed. "
        + note
    )
    fields = {
        key: source[key]
        for key in (
            "title",
            "year",
            "publisher",
            "doi",
            "accessed",
            "rights",
            "rights_url",
            "sha256",
        )
    }
    b.tables["sources"].append(
        dict(
            fields,
            source_id=sid,
            track=b.track,
            notes=note,
            url=source["url"].split("#")[0] + ("#page=3" if later else "#page=2"),
        )
    )
    b.credits[sid] = {
        "authors": source["authors"],
        "doi": source["doi"],
        "version": version,
        "license": source["rights"],
        "license_url": source["rights_url"],
        "changes": changes,
        "sha256_basis": "Original source PDF.",
    }
    b.condition(
        cid,
        "IN718",
        "forged",
        "AMS 5663 forging, solution treated at 1233 K. Aging schedule unspecified."
        if later
        else "Hot forged after heating to 1473 K, solution 1233 K for 1 h, water quench, ages at 993 and 898 K for 8 h each.",
        "fatigue specimen"
        if later
        else "hourglass fatigue specimen, minimum diameter 4.5 or 6 mm",
        "Tension–tension, stress ratio 0.01. Orientation unspecified. " + note,
        reported="INCONEL 718",
    )
    figure = "Fig. 4, p. 261" if later else "Fig. 3, p. 343"
    for order, (T, amp, n, mark) in enumerate(_FIG4 if later else _FIG3, 1):
        event = mark != "runout"
        approx = not mark or not event
        loc = f"{figure}, {T} K, marker {order}" + (
            " and " + mark if not approx else ""
        )
        flags = ["orientation unknown"]
        if not event:
            flags.append("right censored")
        if approx:
            flags.append("digitized")
        load = {
            "case_id": f"{cid}-{order:02d}",
            "control": "load",
            "mode": "uniaxial tension–tension",
            "stress_amplitude_MPa": str(amp),
            "ratio": "0.01",
            "ratio_kind": "stress",
            "waveform": "sinusoidal",
            "endpoint": "failure" if event else "not broken",
            "approximate": approx,
            "nominal_loading_frequency_Hz": None
            if later
            else ("4" if T == 4 else "10"),
        }
        if approx:
            load.update(
                log10_count_reading_allowance=0.035 if later else 0.02,
                stress_amplitude_reading_allowance_MPa=10,
            )
        if later:
            load.update(frequency_options_Hz=[4, 5])
        else:
            load.update(minimum_diameter_options_mm=[4.5, 6])
        b.tables["loading"].append(
            {
                "source_id": sid,
                "condition_id": cid,
                "locator": loc,
                "life_unit": "cycle",
                "event_observed": int(event),
                "details_json": json.dumps(load, sort_keys=True),
            }
        )
        step = (
            "Read a symbol centre on linear amplitude and log10 cycle axes. Keep extraction allowances separate from experimental uncertainty."
            if approx
            else "Use the caption's exact amplitude and count. Check the corresponding marker without double counting."
        )
        b.add(
            sid,
            cid,
            "fatigue_life_cycles",
            str(n),
            "1",
            locator=loc,
            temp=str(T),
            temp_unit="K",
            method="uniaxial_cyclic",
            statistic="plotted endpoint" if approx else "reported endpoint",
            n="1",
            basis="digitized" if approx else "measured",
            history={"solution_treatment_K": 1233, "loading_direction": "uniaxial"},
            flags=flags,
            notes=step + " " + note,
            steps=(step,),
        )


def build():
    b = ObservationRows("cold fatigue", {"1": ("1", 1)}, {})
    sources = json.loads(
        (ROOT / "tools/data/low_temperature.json").read_text(encoding="utf-8")
    )["sources"]
    _study(b, False, sources["lt-ono"])
    _study(b, True, sources["lt-ono-2006"])
    return canonical(b.result())


if __name__ == "__main__":
    from opensolids.observations._cold_fatigue import COLD_FATIGUE_SHA256

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    raw = build()
    if sha256(raw).hexdigest() != COLD_FATIGUE_SHA256:
        raise IntegrityError("Review the cryogenic fatigue pack")
    if args.write:
        PACK.write_bytes(raw)
    if raw != PACK.read_bytes():
        raise IntegrityError("Rebuild cold_fatigue.json")
    print("Verified 25 high-cycle fatigue endpoints on two IN718 forging records.")
