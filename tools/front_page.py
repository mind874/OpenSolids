"""Generate the package description from GitHub's introduction with tag-pinned links."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from opensolids import __version__

ROOT = Path(__file__).resolve().parents[1]


def render(version=__version__):
    markdown = (ROOT / "README.md").read_text(encoding="utf8").removeprefix("# ")
    markdown = re.sub(
        r"^For this source checkout,.*\n\n", "", markdown, flags=re.MULTILINE
    )

    def href(m):
        url = m[1]
        if url.startswith("https://"):
            return m[0]
        raw = url.startswith("docs/assets/") and url.endswith((".svg", ".jpg", ".png"))
        host = (
            "raw.githubusercontent.com/mind874/OpenSolids"
            if raw
            else "github.com/mind874/OpenSolids/blob"
        )
        return f"](https://{host}/v{version}/{url})"

    return re.sub(r"\]\(([^)\s]+)\)", href, markdown)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    dst = ROOT / "README.pypi.md"
    content = render().encode()
    if cli.parse_args().check:
        if dst.read_bytes() != content:
            raise SystemExit("Update README.pypi.md with python tools/front_page.py")
    else:
        dst.write_bytes(content)
