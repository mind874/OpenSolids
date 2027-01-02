"""Audit a wheel installation, both distribution archives and the numerical controls.

Use an isolated, non-editable installation of the candidate. No network requests.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import platform
import re
import sys
import tarfile
import tomllib
import zipfile
from importlib import import_module, metadata
from pathlib import Path

import opensolids as osl
from opensolids.providers._pack_io import PACKAGES, data_lock

ROOT = Path(__file__).resolve().parents[1]
NOTICE = ("LICENSE", "NOTICE.md")
PACK_COUNTS = {
    "curated-public": (63, 10, 93, 444),
    "nist-cryo": (10, 10, 21, 0),
    "ntrs": (8, 1, 16, 16),
    "mil-hdbk-5": (0, 0, 0, 0),
}
OBS_COUNTS = {
    "bam-pilot": (234, 1),
    "bending": (54, 1),
    "compression": (57, 0),
    "cryogenic": (64, 20),
    "tensile": (92, 2),
    "thermomechanical": (184, 16),
    "low-temperature": (568, 43),
    "elevated-aluminum": (508, 0),
    "surface-tests": (58, 0),
    "copper-fatigue": (117, 0),
    "nasa-rods": (252, 0),
    "dlr-tension": (413, 0),
    "cold-fatigue": (25, 0),
    "nasa-nickel": (32, 0),
    "reversals": (72, 0),
    "creep": (36, 7),
    "expansion": (192, 96),
    "cucrzr": (75, 9),
    "experimental": (451, 61),
    "reports": (78, 10),
    "ambench": (744, 8),
    "steel": (61, 2),
    "thermal": (105, 16),
    "service": (90, 1),
    "supplement": (4, 1),
}
C101_EXCLUSIONS = "278739c74c22f30fff19e86915639cdde0e4430a49d09403964fb19d732b2b0d"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def check_record(content, info):
    record = info + "/RECORD"
    rows = list(csv.reader(io.StringIO(content[record].decode("utf8"))))
    require(
        len(content) == len(rows) and {r[0] for r in rows} == set(content),
        "Incomplete wheel RECORD",
    )
    for filename, signature, size in rows:
        if filename == record:
            require(not signature and not size, "Invalid RECORD self-entry")
        else:
            raw = content[filename]
            expected = (
                base64.urlsafe_b64encode(hashlib.sha256(raw).digest())
                .rstrip(b"=")
                .decode()
            )
            require(
                signature == "sha256=" + expected and size == str(len(raw)),
                f"Incorrect wheel RECORD for {filename}",
            )


def expected_files():
    """Build an allowlist from code modules and the reviewed packaging manifest."""
    result = {"opensolids/explorer.html": ROOT / "materials" / "explorer.html"}
    for name in ("opensolids", *PACKAGES.values()):
        folder = (
            (ROOT if name == "opensolids" else ROOT / "packages" / name) / "src" / name
        )
        paths = list(folder.rglob("*.py"))
        if name == "opensolids":
            paths.extend(
                folder / key
                for key in (
                    "data-lock.json",
                    "observations/pilot.json",
                    "observations/experimental.json",
                    "observations/_reports/reports.json",
                    "observations/_ambench/ambench.json",
                    "observations/_steel/steel.json",
                    "observations/_thermal/thermal.json",
                    "observations/_thermomechanical/thermomechanical.json",
                    "observations/_low_temperature/low_temperature.json",
                    "observations/_elevated_aluminum/elevated_aluminum.json",
                    "observations/_surface_tests/surface_tests.json",
                    "observations/_copper_fatigue/copper_fatigue.json",
                    "observations/_nasa_rods/nasa_rods.json",
                    "observations/_dlr_tension/dlr_tension.json",
                    "observations/_cold_fatigue/cold_fatigue.json",
                    "observations/_nasa_nickel/nasa_nickel.json",
                    "observations/_service/service.json",
                    "observations/_supplement/supplement.json",
                    "observations/_bending/bending.json",
                    "observations/_compression/compression.json",
                    "observations/_cryogenic/cryogenic.json",
                    "observations/_tensile/tensile.json",
                    "observations/_reversals/reversals.json",
                    "observations/_creep/creep.json",
                    "observations/_expansion/expansion.json",
                    "observations/_cucrzr/cucrzr.json",
                )
            )
        else:
            provider = next(k for k, v in PACKAGES.items() if v == name)
            paths.extend(
                folder / key for key in data_lock()["packs"][provider]["files"]
            )
        for path in paths:
            require(
                path.is_file() and not path.is_symlink(),
                f"Missing or linked source {path}",
            )
            result[path.relative_to(folder.parent).as_posix()] = path
    return result


def verify_archives(directory):
    version = osl.__version__
    prefix = f"opensolids-{version}"
    info = prefix + ".dist-info"
    wheel = directory / (prefix + "-py3-none-any.whl")
    sdist = directory / (prefix + ".tar.gz")
    require(
        set(directory.iterdir()) == {wheel, sdist},
        "Expected exactly the candidate wheel and source archive",
    )
    require(not wheel.is_symlink() and not sdist.is_symlink(), "Linked build artifact")
    files = expected_files()
    with zipfile.ZipFile(wheel) as binary:
        require(
            len(binary.namelist()) == len(set(binary.namelist())),
            "Duplicate wheel path",
        )
        content = {path: binary.read(path) for path in binary.namelist()}
    extras = {
        info + "/" + k
        for k in (
            "WHEEL",
            "entry_points.txt",
            "METADATA",
            "RECORD",
            "licenses/LICENSE",
            "licenses/NOTICE.md",
        )
    }
    delta = set(content) ^ (set(files) | extras)
    require(not delta, f"Unexpected wheel inventory {sorted(delta)}")
    check_record(content, info)
    for key, path in files.items():
        require(content[key] == path.read_bytes(), f"Wheel diverges from source {key}")
    for key in NOTICE:
        require(
            content[f"{info}/licenses/{key}"] == (ROOT / key).read_bytes(),
            f"License mismatch {key}",
        )
    source = {path.relative_to(ROOT).as_posix(): path for path in files.values()}
    source.update(
        {
            name: ROOT / name
            for name in (
                *NOTICE,
                ".gitignore",
                "pyproject.toml",
                "README.md",
                "README.pypi.md",
            )
        }
    )
    with tarfile.open(sdist, "r:gz") as archive:
        names = set()
        for member in archive:
            require(
                member.isfile() and member.name.startswith(prefix + "/"),
                f"Bad sdist member {member.name}",
            )
            name = member.name[len(prefix) + 1 :]
            require(
                name not in names and name in (*source, "PKG-INFO"),
                f"Unexpected sdist path {name}",
            )
            names.add(name)
            with archive.extractfile(member) as stream:
                expected = (
                    source[name].read_bytes()
                    if name in source
                    else content[info + "/METADATA"]
                )
                require(stream.read() == expected, f"Source artifact mismatch {name}")
        require(names == set(source) | {"PKG-INFO"}, "Incomplete source distribution")
    return content, {
        path.name: {"sha256": digest(path.read_bytes()), "size": path.stat().st_size}
        for path in (wheel, sdist)
    }


def verify_origin(content):
    install = metadata.distribution("opensolids")
    require(
        install.version == osl.__version__, "Installation metadata version mismatch"
    )
    site = Path(install.locate_file("")).resolve()
    entries = [
        e
        for e in install.entry_points
        if e.group == "console_scripts" and e.name == "opensolids"
    ]
    require(
        len(entries) == 1 and entries[0].value == "opensolids.cli.main:main",
        "Broken CLI entry point",
    )
    for name in PACKAGES.values():
        try:
            package = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        owned = package.files
        require(
            owned
            and all(str(p).split("/")[0].endswith(".dist-info") for p in owned)
            and package.version == osl.__version__,
            f"Legacy distribution may also own {name}. Install OpenSolids in a fresh environment.",
        )
    for name in ("opensolids", *PACKAGES.values()):
        module = import_module(name)
        require(
            Path(module.__file__).resolve() == site / name / "__init__.py",
            f"Unexpected import location {name}",
        )
        require(
            module.__version__ == osl.__version__, f"Mismatched package version {name}"
        )
    for relative, data in content.items():
        if relative.endswith(".dist-info/RECORD"):
            continue
        path = site / relative
        require(
            not path.is_symlink() and path.read_bytes() == data,
            f"Not installed from candidate {relative}",
        )
    for name in ("opensolids", *PACKAGES.values()):
        installed = {
            p.relative_to(site).as_posix()
            for p in (site / name).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        }
        require(
            installed == {p for p in content if p.startswith(name + "/")},
            f"Stale package files under {name}",
        )


def verify_exclusions():
    """Exclude the disputed cold-drawn stock, even if an older screen accepted it."""
    content = (ROOT / "docs/decisions/c101_exclusions.csv").read_bytes()
    require(digest(content) == C101_EXCLUSIONS, "Review C101 exclusion decisions")
    exclusions = list(csv.DictReader(io.StringIO(content.decode("utf-8"))))
    blocked = {r["row_id"] for r in exclusions}
    require(
        len(blocked) == len(exclusions) == 15
        and all(
            row["condition_id"] == "cv-mono-c101"
            and row["rule"] == "c101-stock-identity"
            for row in exclusions
        ),
        "Invalid C101 exclusion inventory",
    )
    catalog = osl.observations.bundled()
    require(
        "cv-mono-c101" not in catalog.conditions,
        "Excluded copper condition in observations",
    )
    observed = {r.row_id for r in catalog.find()}
    active = set()
    for item in osl.search():
        mat = osl.material(item.id)
        for key in item.property_coverage:
            for row in mat.curve(key).metadata.get("evidence", ()):
                require(row["row_id"] not in active, "Repeated numerical row")
                active.add(row["row_id"])
    require(
        len(active) == 460 and active.isdisjoint(observed),
        "Overlapping or incomplete evidence",
    )
    require(
        blocked.isdisjoint(active | observed), "Disputed copper stock was activated"
    )


def verify_runtime():
    receipt = osl.verify_installation()
    require(
        receipt["explorer_sha256"]
        == digest((ROOT / "materials" / "explorer.html").read_bytes()),
        "Wrong offline material explorer",
    )
    actual = {
        key: tuple(
            record[k] for k in ("materials", "sources", "properties", "discrete_points")
        )
        for key, record in receipt["providers"].items()
    }
    require(
        actual == PACK_COUNTS and receipt["materials"] == 81,
        f"Review inventory {actual}",
    )
    obs = {key: (r["records"], r["held"]) for key, r in receipt["observations"].items()}
    require(
        obs == OBS_COUNTS
        and (receipt["observation_conditions"], receipt["observation_sources"])
        == (234, 59),
        f"Review observation inventory {obs}",
    )
    for item in (
        "IN718",
        "IN625",
        "CuCrZr",
        "AlSi10Mg",
        "C101",
        "C110",
        "SS316L",
        "316L AM",
        "T6511",
        "6061-T6511",
        "316/316L",
    ):
        try:
            osl.material(item)
        except osl.MaterialUnavailableError:
            continue
        raise ValueError(f"Generic identity accepted {item}")
    for pack in data_lock()["packs"].values():
        for item in pack["retired"]:
            try:
                osl.material(item)
            except osl.WithdrawnError:
                continue
            raise ValueError(f"Retired identity exposed {item}")
    for name in osl.list_material_ids(include_provider_records=True):
        mat = osl.material(name)
        require(mat.sources and mat.available_properties(), f"Empty condition {name}")
        for key in mat.available_properties():
            curve = mat.curve(key)
            require(curve.source_ref in mat.sources, f"Unknown source {name}.{key}")
            require(
                not curve.supports(curve.valid_T_max + 1), f"Range failure {name}.{key}"
            )
    verify_exclusions()
    return receipt


def check(directory, tag=None):
    import condition_gate
    import handbook_tables
    import nist_gate
    import observation_gate
    import point_gate
    import profile_gate

    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf8"))[
        "project"
    ]["version"]
    require(version == osl.__version__, "Project and candidate versions differ")
    if tag is not None:
        require(
            re.fullmatch("v?" + re.escape(version), tag),
            f"Release tag must match {version}",
        )
    content, artifacts = verify_archives(directory)
    verify_origin(content)
    receipt = verify_runtime()
    equations = nist_gate.check()
    points = point_gate.check()
    observations = observation_gate.check()
    estimates = profile_gate.check()
    conditions = condition_gate.check()
    require(
        equations["status"]
        == points["status"]
        == observations["status"]
        == estimates["status"]
        == conditions["status"]
        == "passed",
        "Failed numerical verification",
    )
    return {
        "status": "passed",
        "python": platform.python_version(),
        "dependencies": {
            pkg: metadata.version(pkg) for pkg in ("numpy", "scipy", "pint", "requests")
        },
        "artifacts": artifacts,
        "installation": receipt,
        "points": points,
        "observation_checks": observations,
        "estimate_checks": estimates,
        "condition_checks": conditions,
        "handbook_tables": handbook_tables.current_controls(),
        "nist": {
            k: v
            for k, v in equations.items()
            if k not in ("module", "controls", "results")
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=ROOT / "dist")
    parser.add_argument(
        "--tag", help="Check the triggering release tag, with optional v prefix"
    )
    args = parser.parse_args(argv)
    try:
        report = check(args.dist, args.tag)
    except (
        KeyError,
        IndexError,
        ValueError,
        OSError,
        TypeError,
        RuntimeError,
        zipfile.BadZipFile,
        tarfile.TarError,
        metadata.PackageNotFoundError,
    ) as exc:
        print(f"Release check failed. {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, allow_nan=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
