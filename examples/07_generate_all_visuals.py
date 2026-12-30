"""Recreate the plot and CSV set, or compare a fresh rendering with checked-in files."""

import argparse
import runpy
from pathlib import Path
from tempfile import TemporaryDirectory

import _plot_style


def render() -> None:
    folder = Path(__file__).resolve().parent
    for filename in (
        "05_plot_property_curves.py",
        "06_plot_policy_behavior.py",
        "09_plot_focus_materials.py",
        "10_plot_multidatabase_6061.py",
    ):
        print(f"Running {filename}", flush=True)
        runpy.run_path(str(folder / filename), run_name="__main__")


def outputs(root):
    return {
        path.relative_to(root)
        for pattern in ("plots/*.png", "data/*.csv")
        for path in root.glob(pattern)
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Report stale assets without changing them.",
    )
    if not parser.parse_args().check:
        render()
        return

    root = _plot_style.ASSETS
    with TemporaryDirectory(prefix="opensolids-plots-") as folder:
        temp = Path(folder)
        try:
            _plot_style.ASSETS = temp
            render()
        finally:
            _plot_style.ASSETS = root
        existing, expected = outputs(root), outputs(temp)
        changed = {
            rel
            for rel in existing & expected
            if (root / rel).read_bytes() != (temp / rel).read_bytes()
        }
        stale = changed | (existing ^ expected)
        if stale:
            raise SystemExit(
                "Check generated assets\n" + "\n".join(map(str, sorted(stale)))
            )
        print(f"Matched {len(expected)} assets byte for byte")


if __name__ == "__main__":
    main()
