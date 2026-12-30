"""Check each legacy package directly and rebuilt from its source archive."""

import argparse
import csv
import io
import subprocess
import sys
import tarfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
VERSION = CORE["version"]
PACKS = ("curated_public", "mil_hdbk_5", "nist_cryo", "ntrs_public")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check_metadata(raw, name):
    meta = BytesParser().parsebytes(raw)
    for key, value in {
        "Name": name.replace("_", "-"),
        "Version": VERSION,
        "Requires-Python": CORE["requires-python"],
        "Requires-Dist": f"opensolids=={VERSION}",
    }.items():
        require(meta.get_all(key) == [value], f"Review {name} {key}")


def check_wheel(path, name):
    info = f"{name}-{VERSION}.dist-info/"
    expected = {info + entry for entry in ("METADATA", "WHEEL", "RECORD")}
    with zipfile.ZipFile(path) as wheel:
        require(sorted(wheel.namelist()) == sorted(expected), f"Extra files in {path}")
        rows = csv.reader(io.StringIO(wheel.read(info + "RECORD").decode("utf-8")))
        require(sorted(r[0] for r in rows) == sorted(expected), f"Bad RECORD in {path}")
        metadata = wheel.read(info + "METADATA")
        check_metadata(metadata, name)
        return metadata


def check_package(package, out):
    name = package.name
    prefix = f"{name}-{VERSION}"
    wheel = prefix + "-py3-none-any.whl"
    direct, rebuilt = out / "direct", out / "rebuilt"
    cmd = [sys.executable, "-m", "build", "--no-isolation", "--outdir"]
    subprocess.run([*cmd, direct, "--wheel", package], check=True)
    # The default build path creates an sdist and then builds a wheel from it.
    subprocess.run([*cmd, rebuilt, package], check=True)
    metadata = check_wheel(direct / wheel, name)
    require(
        check_wheel(rebuilt / wheel, name) == metadata,
        f"Rebuilt metadata differs for {name}",
    )
    files = {
        "pyproject.toml": (package / "pyproject.toml").read_bytes(),
        "PKG-INFO": metadata,
        ".gitignore": (ROOT / ".gitignore").read_bytes(),
    }
    with tarfile.open(rebuilt / (prefix + ".tar.gz"), "r:gz") as archive:
        for member in archive:
            key = member.name.removeprefix(prefix + "/")
            require(
                member.isfile() and key != member.name and key in files,
                f"Unexpected source archive entry {member.name}",
            )
            with archive.extractfile(member) as stream:
                require(stream.read() == files.pop(key), f"Mismatch in {member.name}")
        require(not files, f"Missing source archive entries for {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Separate from dist/")
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    packages = [ROOT / "packages" / ("opensolids_data_" + s) for s in PACKS]
    require(
        {p.parent for p in (ROOT / "packages").glob("*/pyproject.toml")}
        == set(packages),
        "Review the list of compatibility packages",
    )
    for package in packages:
        check_package(package, out)
    print(f"Verified {len(PACKS)} metadata-only packages for OpenSolids {VERSION}")


if __name__ == "__main__":
    main()
