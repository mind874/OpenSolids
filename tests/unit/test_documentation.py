"""Keep user-facing examples and local citations usable in a release checkout."""

import json
import re
import shlex
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

from opensolids.cli.main import main

ROOT = Path(__file__).resolve().parents[2]
GUIDES = sorted(
    path.relative_to(ROOT).as_posix()
    for glob in (
        "README*.md",
        "llms.txt",
        "docs/**/*.md",
        "examples/README.md",
        "materials/README.md",
        "materials/material_sources.md",
        "materials/profiles/**/*.md",
        "packages/README.md",
        "tests/fixtures/verification/README.md",
    )
    for path in ROOT.glob(glob)
)
ARCHIVE = ROOT / ".research-work/evidence.sqlite"


@pytest.mark.parametrize("filename", GUIDES)
def test_documented_lookups_and_links(filename, capsys):
    page = ROOT / filename
    markdown = page.read_text(encoding="utf-8")
    # Only execute Python examples in the repository's own user guides, in
    # reading order. Later blocks may use objects introduced on the same page.
    scope = {}
    for block in re.finditer(
        r"^```python\n(.*?)^```", markdown, re.MULTILINE | re.DOTALL
    ):
        example = block[1]
        compiled = compile(
            "\n" * markdown.count("\n", 0, block.start(1)) + example, filename, "exec"
        )
        if ".research-work/evidence.sqlite" in example and not ARCHIVE.is_file():
            continue
        exec(compiled, scope)  # noqa: S102 - repository-owned samples tested like doctest
    capsys.readouterr()
    for command in re.findall(
        r"^opensolids ((?:(?:get|profiles|coverage|describe|evaluate|observations|point|search) .+|explore .*--url-only))$",
        markdown,
        re.MULTILINE,
    ):
        assert main(shlex.split(command)) == 0
        io = capsys.readouterr()
        assert not io.err and json.loads(io.out), command

    links = re.findall(r"\]\(([^)\s]+)\)", markdown)
    links.extend(re.findall(r'<(?:a|img)\b[^>]*?\b(?:href|src)="([^"]+)"', markdown))
    for target in links:
        url = urlsplit(target)
        if url.scheme or url.netloc:
            continue
        path = (page.parent / unquote(url.path)).resolve() if url.path else page
        assert path.is_relative_to(ROOT) and path.exists(), target
        if url.fragment and path.suffix == ".md":
            document = path.read_text(encoding="utf-8")
            headers = re.findall(r"^#+ (.+)$", document, re.MULTILINE)
            anchors = {
                re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headers
            }
            anchors.update(re.findall(r'<a name="([^"]+)"></a>', document))
            assert unquote(url.fragment) in anchors, target
