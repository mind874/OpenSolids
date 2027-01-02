"""Condition identifiers are source scoped. Only explicit, reviewed joins share a handle."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, fields, replace


def digest(value) -> str:
    raw = json.dumps(
        value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":")
    )
    return hashlib.sha256(raw.encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class Step:
    """One operation in source order. An empty field means unreported."""

    operation: str
    temperature_K: float | None = None
    duration_s: float | None = None
    cooling: str = ""
    details: str = ""


@dataclass(frozen=True, slots=True)
class Limit:
    """A supplier acceptance bound. Never a specimen test or design allowable."""

    property: str
    side: str
    value: float
    unit: str
    scope: str
    locator: str


@dataclass(frozen=True, slots=True)
class Transition:
    """A reported transformation or melting interval, without a phase model."""

    event: str
    minimum_K: float
    maximum_K: float
    source: str
    locator: str
    details: str


@dataclass(frozen=True, slots=True)
class Condition:
    """A searchable identity. Never infer material equivalence from a matching label."""

    id: str
    name: str
    family: str
    alloy: str
    route: str
    treatment: str
    state: str
    variant: str = ""
    temper: str = ""
    form: str = ""
    orientation: str = ""
    surface: str = ""
    manufacturer: str = ""
    composition: str = ""
    details: str = ""
    build_direction: str = ""
    grain_orientation: str = ""
    work_history: str = ""
    prior_exposure: str = ""
    relative_density: float | None = None
    porosity: float | None = None
    steps: tuple[Step, ...] = ()
    limits: tuple[Limit, ...] = ()
    transitions: tuple[Transition, ...] = ()
    parameters: tuple[tuple[str, str], ...] = ()
    sources: tuple[str, ...] = ()
    references: tuple[str, ...] = ()
    observations: tuple[str, ...] = ()
    observation_sha256: str = ""
    compatibility: str = ""
    kind: str = "study"
    aliases: tuple[str, ...] = ()
    properties: tuple[str, ...] = ()
    nominal_properties: tuple[str, ...] = ()
    evidence_properties: tuple[str, ...] = ()
    held: int = 0
    assumptions: tuple[str, ...] = ()
    reported_designation: str = ""

    @property
    def condition_id(self) -> str:
        return self.id

    @property
    def pressure_Pa(self) -> float | None:
        """Fixed contact load per area, independent of any process pressure."""
        if self.kind not in ("interface", "bonded_pair"):
            return None
        value = dict(self.parameters).get("pressure_Pa")
        return float(value) if value is not None else None

    @property
    def process(self):
        """The process family is for navigation only. Route is always retained."""
        from ..canonical_catalog import AM_ROUTES

        if self.route in AM_ROUTES or self.id.startswith(
            ("obs:aa-adams-", "obs:aa-shenton-")
        ):
            return "AM"
        if self.route in (
            "wrought",
            "conventional",
            "stock",
            "forged",
            "extruded",
            "cast",
            "rolled",
        ):
            return "conventional"
        return self.route

    def as_dict(self) -> dict:
        data = asdict(self)
        data["parameters"] = dict(self.parameters)
        data["process"] = self.process
        return json.loads(json.dumps(data, allow_nan=False))

    @classmethod
    def from_dict(cls, data):
        checked = dict(data)
        reported_process = checked.pop("process")
        for key, cls_type in (
            ("steps", Step),
            ("limits", Limit),
            ("transitions", Transition),
        ):
            checked[key] = tuple(cls_type(**s) for s in checked[key])
        checked["parameters"] = tuple(sorted(checked["parameters"].items()))
        for key in fields(cls):
            if isinstance(checked[key.name], list):
                checked[key.name] = tuple(checked[key.name])
        result = cls(**checked)
        if result.process != reported_process:
            raise ValueError("Inconsistent manufacturing route")
        return result


def alloy_name(value):
    return {
        "Al6061-T6": "Al6061",
        "Al6061-T6511": "Al6061",
        "6061-T6": "Al6061",
        "6061-T6511": "Al6061",
        "6061": "Al6061",
        "Al6061-modified": "A6061-RAM2",
        "C110": "C11000",
        "C101": "C10100",
    }.get(value, value)


def family(value):
    if value.startswith(("Al", "A6061-")):
        return "Aluminum"
    if value.startswith(
        ("Cu", "Brass", "AMZIRC", "GlidCop", "C101", "C110", "GRCop", "OFHC", "SRM 736")
    ):
        return "Copper"
    if value.startswith(("IN", "Hastelloy", "Haynes", "NASA HR-1")):
        return "Nickel"
    if value.startswith(("SS", "15-5", "17-4", "JBK-75", "SRM 1155a")):
        return "Steel"
    return "Other"


def cycle(operation, celsius=None, hours=None, cooling="", details=""):
    return Step(
        operation,
        None if celsius is None else round(celsius + 273.15, 8),
        None if hours is None else hours * 3600,
        cooling,
        details,
    )


def _bhandari_steps(state):
    """Parse only the closed grammar used by reviewed Bhandari table rows."""
    steps = []
    for token in state.split(", "):
        hold = re.fullmatch(
            r"(stress relief|age|solution|annealed|then) (\d+) °C (\d+) (min|h)", token
        )
        final = re.fullmatch(r"cool to (\d+) °C to (?:total )?\d+ h(?: total)?", token)
        if token in ("hot rolled", "HIP"):
            steps.append(Step(token))
        elif hold:
            tag, t, d, unit = hold.groups()
            steps.append(
                cycle(
                    "age" if tag == "then" else tag,
                    int(t),
                    int(d) / (60 if unit == "min" else 1),
                )
            )
        elif final:
            steps.append(
                cycle(
                    "age",
                    int(final[1]),
                    details=token + ". Total cycle time, individual hold unknown.",
                )
            )
        elif token in ("air cool", "quench", "water quench", "quenched"):
            steps[-1] = replace(steps[-1], cooling=token)
        else:
            raise ValueError(f"Unreviewed process step {token}")
    return tuple(steps)


def attributes(ident, alloy, state):
    """Index the metallurgical operation, never the surface or a substring of it.

    The source state is preserved verbatim even for unclassified histories.
    Temperatures here describe processing, never the property support.
    """
    treatment, temper, steps = "unspecified", "", ()
    if ident.startswith("dlr19-cucrzr-"):
        t, h = ident.split("-")[-2:]
        treatment = "thermal_exposure" if h != "0h" else "cold_worked"
        steps = (Step("cold working"),)
        if h != "0h":
            steps += (Step("thermal exposure", float(t[:-1]), 3600 * int(h[:-1])),)
    elif ident.startswith("degroh07-"):
        hip = "-84hip-" in ident
        treatment = "hip" if hip else "hard_drawn"
        steps = (Step("HIP" if hip else "hard draw"),)
        if ident.endswith("-935"):
            treatment = "simulated_braze"
            steps += (
                Step(
                    "simulated braze hold",
                    1208.15,
                    1350,
                    "1.7 °C/min to 871 °C",
                    "± 150 s hold, start at 25 °C. No joint.",
                ),
                Step("cool", 1144.15, cooling="2.8 °C/min to 538 °C"),
                Step("cool", 811.15, cooling="free cooling to room temperature"),
            )
    elif ident.startswith("singh05-cucrzr-"):
        treatment = "precipitation_hardened" if ident.endswith("-pa") else "overaged"
        steps = (
            Step("solution anneal", 1233, 10800, "water quench"),
            Step("prime age", 733, 10800),
        )
        if treatment == "overaged":
            steps += (
                Step(
                    "vacuum anneal",
                    873,
                    3600 if ident.endswith("-ht1") else 14400,
                    "water quench",
                ),
            )
    elif ident.startswith("lt-cucrzr-lpbf-"):
        code = ident.split("-")[3]
        treatment = {
            "ab": "as_built",
            "da": "direct_aged",
            "sa": "solution_annealed",
            "saa": "solution_aged",
        }[code]
        if code in ("sa", "saa"):
            steps += (cycle("solution anneal", 950, 0.5, "furnace"),)
        if code in ("da", "saa"):
            steps += (cycle("age", 500, 2),)
    elif ident.startswith("lt-in718-slm-"):
        treatment = "solution_double_aged"
        steps = (
            cycle("solution", 980, 1),
            cycle("age", 720, 8, "55 °C/h to 620 °C"),
            cycle("age", 620, 8),
        )
    elif ident.startswith(("lc-lehmhus-", "alsi10mg-lpbf-sr-")):
        treatment = "stress_relieved"
        steps = (cycle("stress relief", 350, 2, "furnace", "on plate, one hour ramp"),)
    elif ident.startswith("lc-candela-"):
        duration = int(ident.split("-")[2][0])
        treatment = "direct_aged" if duration else "as_built"
        if duration:
            steps = (cycle("age", 550, duration, "oven, 150 °C/h", "nitrogen"),)
    elif ident.startswith("lc-xie-"):
        treatment = "direct_aged"
        steps = (cycle("age", 500, 1, "furnace", "nitrogen"),)
    elif ident.startswith(("cucrzr-lpbf-", "lc-zheng-")) and "bhandari" not in ident:
        code = ident.split("-")[2]
        treatment = {
            "ab": "as_built",
            "st": "solution_treated",
            "dat": "direct_aged",
            "sat": "solution_aged",
        }[code]
        if code in ("st", "sat"):
            steps += (cycle("solution", 980, 0.5, "water quench"),)
        if code in ("dat", "sat"):
            steps += (cycle("age", 490, 1, "air"),)
    elif ident == "cucrzr-lpbf-bhandari":
        treatment = "solution_treated"
        steps = (cycle("solution", 1000, 9),)
    elif ident.startswith("lc-biffi-"):
        treatment = "as_built" if ident.endswith("-ab") else "solution_aged"
        if treatment == "solution_aged":
            steps = (
                cycle("solution", 1000, 1, "water quench"),
                cycle("age", 580, 5, "air"),
            )
    elif ident.startswith(("lc-akwaboa-", "aa-hosseini-")):
        treatment = "as_fabricated"
    elif ident.startswith("as-di-"):
        if ident.endswith("-t5"):
            treatment, temper = "T5", "T5"
            steps = (cycle("artificial age", 160, 4, "air"),)
        else:
            treatment, temper = "T6R", "T6R"
            steps = (
                cycle("solution", 510, 1 / 6, "water quench"),
                cycle("artificial age", 160, 6, "air"),
            )
    elif ident.startswith("grcop-") and ident.endswith("-bhandari"):
        treatment = "hip_unconfirmed"
    elif ident.startswith("grcop-42-lpbf-"):
        treatment = "as_built" if "-ab-" in ident else "annealed"
        if treatment == "annealed":
            steps = (cycle("anneal", 700, 0.5, "furnace", "air"),)
    elif ident.startswith("tm-lpbf-"):
        treatment = "hip"
        steps = (cycle("HIP"),)
    elif ident.startswith("sx-"):
        treatment = "thermally_cycled"
    elif ident.startswith("in718-lpbf-") and "-pht" in ident:
        treatment = "solution_aged" if ident.endswith("3") else "solution_double_aged"
        steps = {
            "1": (
                cycle("solution", 980, 1, "air"),
                cycle("age", 720, 8, "furnace, 55 °C/h to 620 °C"),
                cycle("age", 620, 8, "air"),
            ),
            "2": (
                cycle("solution", 1065, 1, "air"),
                cycle("age", 760, 10, "furnace to 650 °C"),
                cycle("age", 650, 8, "air"),
            ),
            "3": (
                cycle("solution", 1020, 0.25, "water quench"),
                cycle("age", 720, 24, "air"),
            ),
        }[ident[-1]]
    elif ident.startswith("in625-lpbf-powder-"):
        if ident.endswith("-as-built"):
            treatment = "as_built"
        else:
            treatment = "stress_relieved"
            steps = (cycle("stress relief", 870, 1, "forced air"),)
            if ident.endswith("-st"):
                treatment = "solution_treated"
                steps += (cycle("solution", 1120, 1, "air"),)
    elif ident.startswith(("in718-waam-", "ni-718-")):
        treatment = "post_treatment_unreported"
    elif ident == "in718-lpbf-as-deposited" or ident.startswith("sup-c110-"):
        treatment = "as_deposited"
    elif ident.endswith("-bhandari"):
        if "HIP" in state:
            treatment = "hip_solution_aged" if "age " in state else "hip_solution"
        elif "annealed" in state:
            treatment = "annealed"
        else:
            treatment = "solution_treated"
        steps = _bhandari_steps(state)
    elif ident.startswith(("ss-bam-st-t-", "ss-bam-st-w-", "ht-lpbf-")):
        treatment = "stress_relieved"
        steps = (cycle("stress relief", 450, 4, "furnace"),)
    elif ident.startswith(("el-bam-in-a-", "ns-718-sonntag-")):
        treatment = "solution_double_aged"
        steps = (
            cycle("heat treatment", 1065, 1.5, "air to 50 °C"),
            cycle("solution", 965, 1, "forced air to 50 °C"),
            cycle("age", 720, 8, "controlled to 620 °C"),
            cycle("age", 620, 8, "air"),
        )
    elif ident.startswith("el-bam-in-c-"):
        treatment = "solution_double_aged"
        steps = (
            cycle("solution", 965, 1, "air to 20 °C"),
            cycle("age", 718, 8, "controlled to 621 °C"),
            cycle("age", 621, 8, "air"),
        )
    elif ident.startswith(("ht-hr-", "ss-bam-st-c-")):
        treatment = "solution_annealed"
        steps = (cycle("solution anneal", 1100, None, "water quench"),)
    elif ident.startswith("lt-cucrzr-cr") or ident in {
        "lt-cucrzr-cczl",
        "lt-cucrzr-cczs",
    }:
        treatment = "cold_worked"
        if ident == "lt-cucrzr-cczl":
            steps = (Step("age hardened on receipt"), Step("cold drawn"))
        elif ident == "lt-cucrzr-cczs":
            steps = (
                cycle("solution", 1000, 2, "water quench"),
                Step("drawn from 8 mm bar"),
                cycle("age", 425, details="up to 4 h in Ar with 1% hydrogen"),
            )
        else:
            steps = (
                Step("vacuum melt"),
                Step("forge"),
                Step("hot roll", 1093),
                Step("solution", 1223, cooling="water quench"),
                Step("cold roll"),
                Step("age", 773, 3600, "water quench"),
                Step("cold roll", details=ident[-2:] + "% final reduction"),
            )
    elif ident == "lt-cucrzr-21017":
        treatment = "formed"
        steps = (
            Step("forge"),
            Step("extrude"),
            Step("deform"),
            Step(
                "form",
                details="Room temperature, rectangular section. Specific process unreported.",
            ),
        )
    elif ident.startswith(("dur-al-", "nl-718-")):
        treatment = (
            "stress_relieved" if ident.startswith("dur-al-") else "hip_solution_aged"
        )
        if ident.startswith("nl-718-"):
            steps = (
                cycle("stress relief", 1065, 1.5, "air", "vacuum"),
                cycle("HIP", 1150, 4, "furnace", "Ar, 100 MPa"),
                cycle("solution", 1066, 1, "quench to 95 °C then air"),
                cycle("age", 718, 8, "furnace to 621 °C"),
                cycle("age", 621, 10, "furnace"),
            )
        else:
            steps = (
                Step("stress relief on plate"),
                Step("wire EDM"),
                Step("hand polish through P4000"),
            )
    elif ident.startswith(("dur-718-", "lt-in718-", "ono04-hcf-", "ono06-hcf-")):
        treatment = {
            "dur-718-eb-ab": "as_built",
            "dur-718-eb-da": "direct_aged",
            "dur-718-eb-ha": "homogenized_aged",
            "dur-718-eb-hsa": "homogenized_solution_aged",
            "dur-718-eb-sa": "solution_aged",
            "dur-718-lpbf-x": "solution_double_aged",
            "lt-in718-age-hardened": "age_hardened",
            "lt-in718-lp-ded": "heat_treated",
            "lt-in718-hot-rolled": "hot_rolled",
            "lt-in718-hot-forged": "solution_double_aged",
            "ono04-hcf-718": "solution_double_aged",
            "ono06-hcf-718": "solution_treated",
            "lt-in718-forged-transverse": "solution_double_aged",
            "lt-in718-forged-compact": "solution_double_aged",
            "lt-in718-ams5663-20k": "solution_treated",
        }.get(ident, "unspecified")
        if ident.startswith("dur-718-eb-") and not ident.endswith("-ab"):
            if ident.endswith(("-ha", "-hsa")):
                steps += (cycle("homogenize", 1095, 1, "air"),)
            if ident.endswith("-hsa"):
                steps += (cycle("solution", 955, 6, "air"),)
            if ident.endswith("-sa"):
                steps += (cycle("solution", 980, 1, "air"),)
            steps += (
                cycle("age", 720, 8, "furnace to 620 °C"),
                cycle("age", 620, 10, "air"),
            )
        elif ident == "dur-718-lpbf-x":
            steps = (
                cycle("solution", 1095, 1, "water"),
                cycle("age", 720, 8, "air"),
                cycle("age", 620, 8, "air"),
            )
        elif ident.startswith("lt-in718-forged-"):
            steps = (
                Step("mill anneal", 1200, 3600),
                Step("machine"),
                Step("solution", 1256, 2700, "air"),
                Step("age", 992, 28800, "furnace to 894 K"),
                Step("age", 894, 36000, "air"),
            )
        elif ident in ("lt-in718-hot-forged", "ono04-hcf-718"):
            steps = (
                Step("hot forge", 1473),
                Step("solution", 1233, 3600, "water quench"),
                Step("age", 993, 28800),
                Step("age", 898, 28800),
            )
        elif ident in ("lt-in718-ams5663-20k", "ono06-hcf-718"):
            steps = (Step("solution", 1233, details="aging schedule unreported"),)
    elif ident == "bast95-718-rupture":
        treatment = "annealed_double_aged"

        def tf(f):
            return round((f - 32) * 5 / 9 + 273.15, 12)

        steps = (
            Step("anneal", tf(1800), 7200, "air", "1800 °F"),
            Step("age", tf(1325), 28800, "furnace at 100 °F/h to 1150 °F", "1325 °F"),
            Step("age", tf(1150), 28800, "air", "1150 °F"),
        )
    elif ident == "bast95-718-tmf":
        treatment = "annealed_double_aged"
        steps = (
            Step("forge"),
            Step("anneal", 1253, 3600, "water quench"),
            Step("age", 997, 28800, "55 K/h to 893 K"),
            Step("age", 893, 28800, "air"),
        )
    elif ident.startswith("allen12-"):
        treatment, temper = state, state
        if state == "T651":
            steps = (Step("solution"), Step("stretch"), Step("artificial age"))
        elif state == "H116":
            steps = (Step("strain harden"),)
    elif ident.startswith("al-6061-t6-rod-"):
        treatment, temper = "exposed_T6", "T6"
        _, _, _, _, kind, temp, hours = ident.split("-")
        steps = (
            Step("T6"),
            Step(
                kind + " exposure",
                (int(temp[:-1]) * 100 + 45967) / 180,
                int(hours[:-1]) * 3600,
            ),
        )
    elif ident.startswith(("t6-casem-", "sup-6061-")):
        treatment, temper = "T6511", "T6511"
    elif ident.startswith(("cv-", "al-6061-t6")):
        treatment, temper = "T6", "T6"
        if ident == "cv-ring":
            steps = (
                Step("solution", duration_s=3600, cooling="water quench"),
                Step("precipitation harden", duration_s=27000, cooling="air"),
            )
    elif (
        ident.startswith("ss316l-lpbf-")
        and ident.endswith("-eichler")
        or ident.startswith("tm-316l-")
        and "no heat treatment" in state
    ):
        treatment = "no_heat_treatment"
    elif ident.startswith("tm-fff-"):
        treatment = "sintered"
    elif ident.startswith("ni-625-b") or ident == "lt-316l-lpbf-ab":
        treatment = "as_built"
    elif ident.startswith(("ss-nasa-", "arl-c110-", "dur-316l-", "c101-annealed-")):
        treatment = "annealed"
    elif ident.startswith("cp-pacheco-") or ident == "ss316l-rolled-eichler":
        treatment = "cold_rolled"
    elif ident == "tm-316l-hot-rolled":
        treatment = "hot_rolled"
    if ident.startswith("dur-316l-bam-"):
        steps = (cycle("anneal", 450, 4, "furnace", "argon, on plate"), Step("polish"))
    return treatment, temper, steps


def enrich(info):
    """Index stated process settings only. Validation-cube parameters stay in notes."""
    from ._chemistry import reported_composition

    key = info.id.partition(":")[2]
    props = {"composition": reported_composition(info)}
    params = dict(info.parameters)
    if key.startswith("dlr19-cucrzr-"):
        t, h = key.split("-")[-2:]
        props.update(
            manufacturer="KME",
            work_history="rolled and cold worked",
            surface="three-layer PVD, alumina speckle pattern for DIC",
            composition="Elbrodur N, Table 2.1, 0.500 wt% Cr and 0.054 wt% Zr",
            prior_exposure=f"{h[:-1]} h at {t[:-1]} K"
            if h != "0h"
            else "no prior ageing hold",
        )
        params.update(
            exposure_h=h[:-1], test_temperature_K=t[:-1], minimum_diameter_mm="5.64"
        )
    if key.startswith("degroh07-"):
        if "-84hip-" not in key:
            props["work_history"] = "hard-drawn rod on receipt"
        if key.endswith("-935"):
            props["prior_exposure"] = "Simulated braze at 935 °C"
    if key.startswith("singh05-cucrzr-"):
        props.update(
            manufacturer="Outokumpu Oyj",
            composition="Cu, 0.73% Cr, 0.14% Zr (reported)",
        )
        params["dose_dpa"] = "0"
    if key.startswith("song26-"):
        props["surface"] = "manually polished with Scotch-Brite, Ra ≈ 0.7 µm"
        if key.endswith("beam2"):
            props["prior_exposure"] = (
                "First electron-beam heating and cooling under vacuum"
            )
    if key.startswith("kringe23-"):
        props["surface"] = "coated for laser heating"
    if key.startswith(("lc-lehmhus-", "alsi10mg-lpbf-sr-")):
        params.update(
            machine="EOS M290",
            power_W="370",
            speed_mm_s="2000",
            hatch_um="90",
            layer_um="60",
            baseplate_K="473.15",
            rotation_deg="67",
        )
        props["build_direction"] = info.orientation.split(" polar")[0]
    if key.startswith("lc-xie-"):
        params.update(
            machine="TruPrint 1000",
            power_W="485",
            speed_mm_s="400",
            hatch_um="90",
            layer_um="30",
            rotation_deg="67",
            atmosphere="Ar",
            wavelength_nm="515",
            substrate="316L",
        )
    if key.startswith(("lt-cucrzr-lpbf-", "lt-316l-lpbf-ab")):
        props["porosity"] = 0.053 if info.alloy == "CuCrZr" else 0.028
        params.update(
            porosity_scope="study mean, six random specimens, not coupon-specific"
        )
    if key.startswith("lc-akwaboa-"):
        params.update(machine="Mlab-cusing-R", atmosphere="Ar")
    if key.startswith("grcop-42-lpbf-"):
        params.update(
            machine="PRIMA Print Sharp 150",
            power_W="270",
            speed_mm_s="730",
            hatch_um="100",
            layer_um="60",
            baseplate_K="363.15",
            rotation_deg="67",
            atmosphere="Ar",
            scan="meander",
        )
        props["manufacturer"] = "M4P (feedstock)"
    if (
        key.startswith("in718-lpbf-")
        and "-pht" in key
        or key.startswith("ni-718-")
        and key.endswith("-noht")
    ):
        params.update(
            machine="LUMEX Avance-25",
            power_W="240",
            speed_mm_s="700",
            hatch_um="110",
            layer_um="50",
            baseplate_K="323.15",
            atmosphere="nitrogen",
        )
    if key.startswith("ni-625-b2-"):
        params.update(
            build="AMB2022-625-CBM-B2",
            machine="EOS M270",
            atmosphere="N₂",
            power_W="195",
            speed_mm_s="800",
            hatch_um="100",
            layer_um="20",
            lot="M341901",
        )
    if key.startswith("ni-625-b3-"):
        params.update(build="AMB2018-625-CBM-B3", machine="EOS M270")
    if key.startswith("nl-718-"):
        params.update(
            machine="SLM 280 dual laser",
            power_W="200",
            speed_mm_s="1200",
            baseplate_K="473.15",
            layer_um="30",
            hatch_um="90",
            spot_um="75",
            scan="7 mm stripes, rotate 67° in 135° window",
            border="150 W, 450 mm/s",
        )
    if key.startswith(("ht-lpbf-", "dur-316l-bam-")):
        params.update(
            power_W="275",
            speed_mm_s="700",
            hatch_um="120",
            layer_um="50",
            atmosphere="Ar",
        )
    if key.startswith("ht-hr-"):
        props.update(work_history="hot rolled", manufacturer="Outokumpu")
    if key.startswith("dur-718-lpbf-"):
        params.update(
            machine="OmniSint-160",
            power_W="167",
            speed_mm_s="700",
            hatch_um="70",
            layer_um="30",
            rotation_deg="45",
        )
    if key.startswith("dur-718-eb-"):
        params.update(machine="Arcam A2X")
    if key.startswith("al-6061-t6-rod-"):
        props.update(work_history="rolled and drawn", prior_exposure=info.state)
    if key == "lt-cucrzr-21017":
        props["work_history"] = info.state
    if key.startswith("lt-cucrzr-cr"):
        props.update(work_history=info.state)
        params.update(final_reduction_pct=key[-2:])
    if key == "cv-ring":
        props["work_history"] = "rolled ring forging"
    if key == "sup-6061-unnotched":
        props["work_history"] = "extruded"
    if key.startswith("lt-cucrzr-ccz"):
        props["work_history"] = info.state
    if "grain_orientation" in params:
        props["grain_orientation"] = params["grain_orientation"]
    if "build_axis" in params:
        props["build_direction"] = params["build_axis"]
    return replace(info, parameters=tuple(sorted(params.items())), **props)
