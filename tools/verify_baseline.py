"""Reproduce the 0.3 research snapshot without switching or writing the checkout."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "87d49703ab3b03c216131582a5cb35f419200442"
INVENTORY = "48f6c24b70a685e391d15456137ddfdf57dc3083545be9c03aea883ea0a5219c"


def relative(name):
    path = Path(name)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Unexpected archive path {name}")
    return path


def _research_files(target, raw):
    src = ROOT / "research"
    manifest = (src / "manifest.sha256").read_bytes()
    if hashlib.sha256(manifest).hexdigest() != INVENTORY:
        raise ValueError("Historical research inventory has changed")
    folder = target / "research"
    folder.mkdir()
    (folder / "manifest.sha256").write_bytes(manifest)
    for line in manifest.decode().splitlines():
        digest, name = line.split("  ", 1)
        path = relative(name)
        data = (src / path).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Historical evidence changed in {path}")
        (folder / path).parent.mkdir(exist_ok=True, parents=True)
        (folder / path).write_bytes(data)
    if raw:
        with (folder / "archive.csv").open(encoding="utf8") as stream:
            for ref in csv.DictReader(stream):
                if not ref["path"]:
                    continue
                path = Path(".research-work") / relative(ref["path"])
                if (target / path).exists():
                    continue
                (target / path).parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(ROOT / path, target / path)


@contextmanager
def baseline(*, research=False, raw=False):
    scratch = ROOT / ".research-work/tmp"
    scratch.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(prefix="historical-", dir=scratch) as d:
        target = Path(d)
        archive = subprocess.check_output(
            ["git", "--no-optional-locks", "archive", "--format=tar", BASE],
            cwd=ROOT,
        )
        with tarfile.open(fileobj=io.BytesIO(archive)) as tree:
            for member in tree:
                if member.isdir():
                    continue
                if not member.isfile():
                    raise ValueError(f"Unexpected member {member.name}")
                name = target / relative(member.name)
                name.parent.mkdir(exist_ok=True, parents=True)
                with tree.extractfile(member) as source:
                    name.write_bytes(source.read())
        if research:
            _research_files(target, raw)
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env.pop("PYTHONOPTIMIZE", None)
        home = target / ".research-work/home"
        home.mkdir(exist_ok=True, parents=True)
        env.update(
            HOME=str(home),
            TMPDIR=d,
            TMP=d,
            TEMP=d,
            XDG_CACHE_HOME=str(home / "cache"),
            PYTHONNOUSERSITE="1",
            PYTHONDONTWRITEBYTECODE="1",
        )
        yield target, env


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--raw", action="store_true", help="Verify the separately stored archival files"
    )
    parser.add_argument(
        "--browser",
        type=Path,
        help="Local Chromium executable for the historical explorer",
    )
    args = parser.parse_args()
    command = [sys.executable, "-I", "-B", "research/run_checks.py"]
    if args.raw:
        command.append("--raw")
    if args.browser:
        command.extend(["--browser", str(args.browser.resolve(strict=True))])
    with baseline(research=True, raw=args.raw) as (target, env):
        return subprocess.run(command, cwd=target, env=env, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
