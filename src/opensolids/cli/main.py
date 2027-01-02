"""Offline lookup and separately staged imports, with structured JSON output."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from .. import (
    __version__,
    conditions,
    coverage,
    describe,
    evaluate,
    explore,
    get,
    migration,
    observations,
    point,
    profiles,
    search,
    verify_installation,
)
from .._numeric import decimal_float
from ..units import UREG

_SELECTORS = (
    "process",
    "condition",
    "source",
    "orientation",
    "build_direction",
    "surface",
    "form",
    "temper",
    "manufacturer",
    "variant",
    "pressure_Pa",
    "kind",
)
_MODE = (*_SELECTORS, "mode", "interpolation")
_FIELDS = ("route", "state", "orientation", "form", "condition_id")
_SEARCH = (*_FIELDS, "surface", "family", "grade")
_EVIDENCE = (
    *_FIELDS,
    "pack_id",
    "locator",
    "track",
    "life_unit",
    "expansion_kind",
    "review_status",
    "material",
    "grade",
    "property",
    "method",
    "source_id",
    "specimen_id",
    "statistic",
    "basis",
    "flag",
    "hold_id",
    "held",
    "event_observed",
)


class _StoreOnce(argparse.Action):
    """A single condition selector must never silently replace an earlier one."""

    def __call__(self, parser, namespace, values, option_string=None):
        if option_string and getattr(namespace, self.dest, None) is not None:
            raise argparse.ArgumentError(self, "specify this option only once")
        setattr(namespace, self.dest, values)


class _Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs, allow_abbrev=False)
        # Single-valued options use None until dispatch. Lists have an explicit
        # append action. Subcommands inherit this parser class.
        self.register("action", None, _StoreOnce)
        # argparse treats -8e1 as an option on some supported Python versions.
        # Only the numeric syntax belongs here. _reading checks it exactly.
        self._negative_number_matcher = re.compile(
            r"^-(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$"
        )


def _argument(parser, name, **kwargs):
    parser.add_argument("--" + name.replace("_", "-"), **kwargs)


def _filters(args, names):
    return {
        name: getattr(args, name) for name in names if getattr(args, name) is not None
    }


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="opensolids")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("verify", help="Verify all installed packs offline")
    gallery = commands.add_parser(
        "explore", help="Open the bundled offline gallery and plots"
    )
    gallery.add_argument(
        "material",
        nargs="?",
        help="Profile, exact record ID or reference family, e.g. '6061 AM' or 'Haynes 230'",
    )
    gallery.add_argument(
        "--url-only",
        action="store_true",
        help="Return the local URL without opening a browser",
    )
    names = commands.add_parser(
        "profiles", help="List condition IDs with numerical support"
    )
    names.add_argument("--process", help="AM or conventional (stock is also accepted)")
    quick = commands.add_parser(
        "get",
        help="Inspect one condition or evaluate a property",
    )
    quick.add_argument("material")
    quick.add_argument("--property", dest="property_key")
    quick.add_argument(
        "--nominal",
        action="store_true",
        help="Read the selected property without assigning a temperature",
    )
    quick.add_argument(
        "--temperature", help="One absolute temperature, default 298.15 K"
    )
    quick.add_argument("--temperature-unit", choices=("K", "degC", "degF"))
    quick.add_argument("--units", help="Output units for a single property")
    quick.add_argument(
        "--describe", action="store_true", help="Show every input and its support"
    )
    sweep = commands.add_parser(
        "sweep", help="Trace one profile property across temperatures"
    )
    sweep.add_argument("material")
    sweep.add_argument("property_key")
    sweep.add_argument(
        "temperature", nargs="+", help="One or more absolute temperatures"
    )
    sweep.add_argument("--units", help="Output units")
    sweep.add_argument("--temperature-unit", choices=("K", "degC", "degF"))
    sweep.add_argument(
        "--missing",
        choices=("raise", "none"),
        help="Fail at gaps (default) or emit a null result for each gap",
    )
    listing = commands.add_parser(
        "conditions", help="Find matching conditions without choosing among them"
    )
    listing.add_argument("material", nargs="?")
    listing.add_argument("--family")
    listing.add_argument(
        "--property",
        action="append",
        help="Repeat for properties that must overlap on one condition",
    )
    listing.add_argument(
        "--analysis", help="Require all analysis inputs (for example transient_thermal)"
    )
    listing.add_argument(
        "--nominal",
        action="store_true",
        help="Find reported values without a temperature",
    )
    listing.add_argument(
        "--range", dest="temperature", nargs=2, metavar=("LOW", "HIGH")
    )
    listing.add_argument("--numerical-only", action="store_true")
    check = commands.add_parser(
        "check-coverage", help="Check property intervals, gaps and analysis inputs"
    )
    check.add_argument("material")
    check.add_argument(
        "--range", dest="temperature", nargs=2, required=True, metavar=("LOW", "HIGH")
    )
    check.add_argument("--properties", nargs="+")
    check.add_argument(
        "--endpoints-only",
        action="store_true",
        help="Check both endpoints and still report interior gaps",
    )
    check.add_argument(
        "--allow-proxies",
        action="store_true",
        help="Explicit composites only. Never fills gaps.",
    )
    export = commands.add_parser(
        "snapshot", help="Export a versioned material selection as JSON"
    )
    export.add_argument("material")
    migrate = commands.add_parser(
        "migration", help="Identify source conditions for a 0.8.0 profile"
    )
    migrate.add_argument("material")
    migrate.add_argument("--process")
    for cmd in (listing, check):
        cmd.add_argument("--temperature-unit", choices=("K", "degC", "degF"))
    for cmd in (listing, check, quick, sweep, export):
        for key in _SELECTORS:
            if key == "pressure_Pa":
                cmd.add_argument(
                    "--pressure-pa",
                    dest=key,
                    type=lambda x: decimal_float(x, "pressure in Pa"),
                    help="Require an exact contact pressure in Pa",
                )
            else:
                _argument(cmd, key)
        if cmd is not listing:
            cmd.add_argument("--mode", choices=("easy", "engineering"))
            cmd.add_argument("--interpolation", choices=("native", "point"))
    availability = commands.add_parser(
        "coverage", help="Find reference support, held observations and gaps by family"
    )
    availability.add_argument("family")
    availability.add_argument("--property", dest="property_key")
    availability.add_argument("--route")
    availability.add_argument(
        "--temperature", help="One numeric temperature, RT or unknown"
    )
    availability.add_argument("--temperature-unit", choices=("K", "degC", "degF"))
    lookup = commands.add_parser(
        "search", help="List available conditions and their coverage"
    )
    lookup.add_argument("query", nargs="?", default="")
    for field in _SEARCH:
        _argument(lookup, field)
    lookup.add_argument("--property", dest="required_properties", action="append")
    lookup.add_argument(
        "--temperature",
        action="append",
        help="Required temperature, repeatable (default K)",
    )
    lookup.add_argument("--temperature-unit", choices=("K", "degC", "degF"))
    lookup.add_argument("--include-unavailable", action="store_true")
    lookup.add_argument("--include-provider-records", action="store_true")
    details = commands.add_parser(
        "describe", help="Show source, methods, supported intervals and exact points"
    )
    details.add_argument("material")
    row = commands.add_parser(
        "point", help="Retrieve one exact reviewed point by its stable row ID"
    )
    row.add_argument("row_id")
    row.add_argument("--purpose", choices=("reference",), required=True)
    row.add_argument("--units")
    calc = commands.add_parser("evaluate", help="Return one traceable reference result")
    calc.add_argument("material")
    calc.add_argument("property")
    calc.add_argument("temperature", nargs="+")
    calc.add_argument("--purpose", required=True, choices=("reference",))
    calc.add_argument("--units", help="Output property unit")
    calc.add_argument("--temperature-unit", choices=("K", "degC", "degF"))
    calc.add_argument(
        "--reference", help="Strain reference in the same temperature units"
    )
    calc.add_argument(
        "--policy",
        choices=("raise", "clamp", "extrapolate"),
        help="Range handling (default raise)",
    )

    obs = commands.add_parser(
        "observations", help="Retrieve reported observations, including holds"
    )
    pack = obs.add_mutually_exclusive_group()
    pack.add_argument(
        "--bundled",
        action="store_true",
        help="Search all installed observations (default)",
    )
    pack.add_argument(
        "--pilot",
        action="store_true",
        help="BAM IN718 dynamic properties and 316L fatigue",
    )
    for option, description in (
        ("experimental", "Additional experiments on six alloy studies"),
        ("reports", "ARL and NASA report extracts"),
        ("ambench", "NIST AM Bench IN625 tension"),
        ("supplement", "Additional C11000 and 6061-T6511 tension"),
        ("service", "316L hot tensile and creep tests"),
        ("steel", "Wrought Type 316 thermal properties"),
        ("thermal", "LPBF AlSi10Mg thermal properties"),
        (
            "tensile",
            "AM tensile tests for IN718, CuCrZr, AlSi10Mg and both GRCop grades",
        ),
        ("bending", "NIST LPBF IN718 rotating beam fatigue and runouts"),
        ("compression", "NIST AM Bench IN625 compression"),
        ("cryogenic", "Cryogenic AlSi10Mg and A6061-RAM2 experiments"),
        ("reversals", "LPBF AlSi10Mg fatigue and runouts in reversals"),
        ("creep", "LPBF and EB-PBF IN718 creep tests"),
        ("expansion", "LPBF GRCop expansion coefficients"),
        ("cold-fatigue", "Forged IN718 fatigue tests from 4 to 293 K"),
        ("nasa-nickel", "IN718 rupture lives and in-phase thermomechanical fatigue"),
        ("dlr-tension", "CuCrZr true stress–strain markers after thermal exposure"),
        ("nasa-rods", "NASA copper alloy strength, ductility and constant-load creep"),
        ("copper-fatigue", "CuCrZr fatigue under load and strain control with holds"),
        ("surface-tests", "CuCrZr infrared and copper alloy thermal fatigue tests"),
        ("elevated-aluminum", "5083-H116 and 6061-T651 tension and creep rates"),
        ("low-temperature", "CuCrZr, IN718 and 316L cryogenic and companion results"),
        ("thermomechanical", "Thermal transport, free expansion and tensile results"),
        ("cucrzr", "Candela and Xie CuCrZr tensile and thermal tests"),
    ):
        pack.add_argument(
            "--" + option,
            action="store_const",
            dest="study",
            const=option.replace("-", "_"),
            help=description,
        )
    pack.add_argument(
        "--database", type=Path, help="Read an explicitly supplied research index"
    )
    pack.add_argument(
        "--reviewed-database",
        type=Path,
        help="Combine current reviews with a matching local archive",
    )
    pack.add_argument(
        "--graham-king",
        type=Path,
        nargs=2,
        metavar=("THERMAL_PDF", "COMPANION_PDF"),
        help="Read local pre-irradiation tests from OSTI 2396429 and 2396436, in that order",
    )
    pack.add_argument(
        "--oliveira",
        type=Path,
        metavar="THESIS_PDF",
        help="Read true CuCrZr stress and strain from a local UFSCar 15656 PDF",
    )
    pack.add_argument(
        "--pereira",
        type=Path,
        metavar="THESIS_PDF",
        help="Read IN718 tension from a local UEPG 5943 PDF",
    )
    task = obs.add_mutually_exclusive_group()
    task.add_argument("--discover", action="store_true")
    task.add_argument("--get", metavar="ROW_ID")
    for field in _EVIDENCE:
        if field not in ("held", "event_observed"):
            _argument(obs, field)
    obs.add_argument(
        "--temperature",
        help="Exact test temperature (kelvin by default), RT or unknown",
    )
    obs.add_argument("--temperature-unit", choices=("K", "degC", "degF"))
    obs.add_argument("--reference-temperature", help="Exact strain reference in kelvin")
    events = obs.add_mutually_exclusive_group()
    events.add_argument("--event-observed", action="store_true", default=None)
    events.add_argument(
        "--right-censored", dest="event_observed", action="store_false", default=None
    )
    held = obs.add_mutually_exclusive_group()
    held.add_argument("--held", action="store_true", default=None)
    held.add_argument("--unheld", dest="held", action="store_false", default=None)

    sync = commands.add_parser(
        "sync", help="Recheck sources into an empty staging directory"
    )
    methods = sync.add_subparsers(dest="provider", required=True)
    nist = methods.add_parser(
        "nist-cryo", help="Compare published NIST columns with the reviewed edition"
    )
    nist.add_argument("--output", type=Path, required=True)
    nist.add_argument("--max-materials", type=int)
    nist.add_argument(
        "--html-dir",
        type=Path,
        help="Verify saved NIST pages offline, with no network fallback",
    )
    ntrs = methods.add_parser("ntrs", help="Stage NTRS metadata and withdrawals")
    ntrs.add_argument("--since", required=True, help="YYYY-MM-DD")
    ntrs.add_argument("--output", type=Path, required=True)
    ntrs.add_argument("--citation-id", dest="citation_ids", action="append", default=[])

    local = commands.add_parser("import", help="Stage one local table for review")
    mil = local.add_subparsers(dest="provider", required=True).add_parser("mil-hdbk-5")
    mil.add_argument("--pdf", required=True, type=Path)
    mil.add_argument("--output", type=Path, required=True)
    for field in (
        "revision",
        "material_slug",
        "material_name",
        "condition",
        "property_key",
        "units",
        "basis",
        "header",
    ):
        _argument(mil, field, required=True)
    mil.add_argument(
        "--page", type=int, required=True, help="PDF page, starting with 1"
    )
    mil.add_argument("--row-count", type=int, required=True)
    mil.add_argument("--temperature-unit", choices=("K", "degC", "degF"), required=True)
    mil.add_argument("--product-form")
    mil.add_argument("--direction")
    return parser


def _reading(text):
    """Refuse decimal inputs that would round onto a different printed coordinate."""
    return decimal_float(text, "temperature")


def _test_temperature(args):
    value = args.temperature
    if value is None or value in ("RT", "unknown"):
        if args.temperature_unit is not None:
            raise ValueError("A temperature unit requires a numerical temperature")
        return value
    if isinstance(value, list):
        return UREG.Quantity([_reading(v) for v in value], args.temperature_unit or "K")
    return UREG.Quantity(_reading(value), args.temperature_unit or "K")


def _dispatch(args):
    if args.command == "verify":
        return verify_installation()
    if args.command == "explore":
        return {"url": explore(args.material, open_browser=not args.url_only)}
    if args.command == "profiles":
        return profiles(process=args.process)
    if args.command == "conditions":
        rows = conditions(
            args.material,
            **_filters(args, _SELECTORS),
            family=args.family,
            properties=args.property,
            analysis=args.analysis,
            temperature_range=_test_temperature(args),
            numerical_only=args.numerical_only,
            nominal=args.nominal,
        )
        return [r.as_dict() for r in rows]
    if args.command == "migration":
        return migration(args.material, process=args.process)
    if args.command in ("check-coverage", "snapshot"):
        model = get(args.material, **_filters(args, _MODE))
        if args.command == "snapshot":
            return model.snapshot()
        return model.check_coverage(
            _test_temperature(args),
            args.properties,
            require_continuous=not args.endpoints_only,
            allow_proxies=args.allow_proxies,
        )
    if args.command == "sweep":
        model = get(args.material, **_filters(args, _MODE))
        temperatures = _test_temperature(args)
        traces = model.sweep(
            args.property_key,
            temperatures,
            source=args.source,
            units=args.units,
            missing=args.missing or "raise",
        )
        return {
            "purpose": "estimate",
            "code_version": __version__,
            "condition_id": model.id,
            "profile": model.name,
            "profile_revision": model.revision,
            "property": args.property_key,
            "temperature_unit": args.temperature_unit or "K",
            "temperatures": temperatures.magnitude.tolist(),
            "source": args.source,
            "results": [t.as_dict() if t is not None else None for t in traces],
        }
    if args.command == "get":
        model = get(args.material, **_filters(args, _MODE))
        if args.nominal:
            if (
                not args.property_key
                or args.describe
                or args.temperature is not None
                or args.temperature_unit is not None
            ):
                raise ValueError(
                    "--nominal takes --property and no temperature or --describe"
                )
            return model.nominal(args.property_key, units=args.units)
        if args.describe:
            if any(
                value is not None
                for value in (
                    args.temperature,
                    args.temperature_unit,
                    args.property_key,
                    args.units,
                )
            ):
                raise ValueError(
                    "--describe shows the whole profile. Omit property, temperature and unit filters."
                )
            return model.describe()
        from .._profiles._series import DEFAULT_K
        from ..units import as_array_with_scalar_flag

        if args.temperature in ("RT", "unknown"):
            raise ValueError("Profile estimates require a numerical temperature")
        temperature = (
            DEFAULT_K
            if args.temperature is None and args.temperature_unit is None
            else _test_temperature(args)
        )
        if args.property_key is not None:
            return model.estimate(
                args.property_key, temperature, units=args.units, source=args.source
            ).as_dict()
        if args.units is not None:
            raise ValueError("--units requires --property")
        values = model.at(temperature)
        return {
            "purpose": "estimate",
            "condition_id": model.id,
            "profile": model.name,
            "family": model.family,
            "process": model.process,
            "description": model.description,
            "profile_revision": model.revision,
            "code_version": __version__,
            "temperature_K": as_array_with_scalar_flag(temperature)[0].item(),
            "properties": {k: v.as_dict() for k, v in values.items()},
            "unavailable": [k for k in model.available_properties() if k not in values],
        }
    if args.command == "coverage":
        return coverage(
            args.family,
            route=args.route,
            property_key=args.property_key,
            temperature=_test_temperature(args),
        )
    if args.command == "search":
        hits = search(
            args.query,
            required_properties=args.required_properties,
            temperature=_test_temperature(args),
            include_provider_records=args.include_provider_records,
            include_unavailable=args.include_unavailable,
            **_filters(args, _SEARCH),
        )
        return [item.as_dict() for item in hits]
    if args.command == "describe":
        return describe(args.material)
    if args.command == "point":
        return point(args.row_id, units=args.units, purpose=args.purpose).as_dict()
    if args.command == "evaluate":
        readings = [_reading(v) for v in args.temperature]
        temperature = readings if len(readings) > 1 else readings[0]
        unit = args.temperature_unit or "K"
        reference = (
            None
            if args.reference is None
            else UREG.Quantity(_reading(args.reference), unit)
        )
        result = evaluate(
            args.material,
            args.property,
            UREG.Quantity(temperature, unit),
            purpose=args.purpose,
            units=args.units,
            T_ref=reference,
            policy=args.policy or "raise",
        )
        return result.as_dict()
    if args.command == "observations":
        if args.database is not None:
            db = observations.open_research(args.database)
        elif args.reviewed_database is not None:
            db = observations.reviewed_research(args.reviewed_database)
        elif args.graham_king is not None:
            db = observations.graham_king(*args.graham_king)
        elif args.oliveira is not None:
            db = observations.oliveira(args.oliveira)
        elif args.pereira is not None:
            db = observations.pereira(args.pereira)
        elif args.pilot:
            db = observations.pilot()
        elif args.study is not None:
            # Names are fixed by the mutually exclusive parser options above.
            db = getattr(observations, args.study)()
        else:
            db = observations.bundled()
        filters = _filters(args, _EVIDENCE)
        temperature = _test_temperature(args)
        if temperature is not None:
            filters["temperature"] = temperature
        if args.reference_temperature is not None:
            filters["reference_temperature"] = _reading(args.reference_temperature)
        if args.get is not None:
            return db.get(args.get, **filters).as_dict()
        rows = db.discover(**filters) if args.discover else db.find(**filters)
        return [item.as_dict() for item in rows]
    if args.command == "sync":
        if args.provider == "nist-cryo":
            from ..providers.nist_cryo.sync import sync_nist_cryo

            return sync_nist_cryo(
                args.output, max_materials=args.max_materials, html_dir=args.html_dir
            )
        from ..providers.ntrs_openapi.sync import sync_ntrs

        return sync_ntrs(
            args.output, since=args.since, curated_citation_ids=args.citation_ids
        )
    if args.command == "import":
        from ..providers.mil_hdbk_5.import_local import import_mil_hdbk_5_pdf

        return import_mil_hdbk_5_pdf(
            args.pdf,
            args.output,
            **{
                k: v
                for k, v in vars(args).items()
                if k not in {"pdf", "output", "command", "provider"}
            },
        )
    raise ValueError(f"Unknown command {args.command}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = _dispatch(args)
        # JSON escapes preserve scientific symbols even on redirected legacy
        # code pages. Readers always receive a stream compatible with UTF-8.
        print(json.dumps(result, indent=2, allow_nan=False))
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        error = {"error": type(exc).__name__, "message": str(exc)}
        if hasattr(exc, "candidates"):
            error["candidates"] = exc.candidates
            error["canonical_id"] = exc.canonical_id
        print(json.dumps(error, allow_nan=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
