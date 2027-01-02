"""Keep user-facing examples and local citations usable in a release checkout."""

import json
import re
import shlex
import tomllib
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

import opensolids as osl
from opensolids.cli.main import main

ROOT = Path(__file__).resolve().parents[2]
GUIDES = sorted(
    path.relative_to(ROOT).as_posix()
    for glob in (
        "README*.md",
        "llms.txt",
        "docs/**/*.md",
        "examples/*.md",
        "materials/README.md",
        "materials/material_sources.md",
        "materials/profiles/**/*.md",
        "packages/README.md",
        "tests/fixtures/verification/README.md",
        f"verification/opensolids-{osl.__version__}.md",
    )
    for path in ROOT.glob(glob)
)
ARCHIVE = ROOT / ".research-work/evidence.sqlite"
REPO = "https://github.com/mind874/OpenSolids"
RAW = "https://raw.githubusercontent.com/mind874/OpenSolids"
TAG = f"v{osl.__version__}"


def release_target(link):
    """Resolve versioned PyPI links locally before the Git tag exists."""
    assert link.startswith("https://"), link
    if link in (REPO, REPO + "/releases", REPO + "/issues"):
        return link
    for prefix in (REPO + "/blob", RAW):
        versioned = f"{prefix}/{TAG}/"
        if link.startswith(versioned):
            return link.removeprefix(versioned)
    assert not link.startswith((REPO, RAW)), f"Unpinned link: {link}"
    return link


@pytest.mark.parametrize("filename", GUIDES)
def test_documented_lookups_and_links(filename, capsys):
    page = ROOT / filename
    markdown = page.read_text(encoding="utf-8")
    # Only execute Python examples in the repository's own user guides, in
    # reading order. Later blocks may use objects introduced on the same page.
    scope = {}
    samples = re.finditer(r"^```python\n(.*?)^```", markdown, re.MULTILINE | re.DOTALL)
    intro = filename in ("README.md", "README.pypi.md")
    if intro:
        assert "python -m pip install opensolids" in markdown
        assert "```python" in markdown and "718-conductivity.svg" in markdown
    for index, block in enumerate(samples):
        example = block[1]
        compiled = compile(
            "\n" * markdown.count("\n", 0, block.start(1)) + example, filename, "exec"
        )
        if ".research-work/evidence.sqlite" in example and not ARCHIVE.is_file():
            continue
        exec(compiled, scope)  # noqa: S102 - repository-owned samples tested like doctest
        if intro and index == 0:
            assert scope["wall"].id == "ref:in718-lpbf-as-deposited"
            assert scope["T"] == 473.15
            assert capsys.readouterr().out.splitlines() == [
                "13.965",
                "489.665",
                "8140.0",
            ]
            assert scope["wall"].estimate("k", scope["T"]).source.url in markdown
    capsys.readouterr()
    for command in re.findall(
        r"^opensolids ((?:(?:get|sweep|profiles|conditions|check-coverage|migration|snapshot|coverage|describe|evaluate|observations|point|search) .+|explore .*--url-only))$",
        markdown,
        re.MULTILINE,
    ):
        assert main(shlex.split(command)) == 0
        io = capsys.readouterr()
        assert not io.err and json.loads(io.out), command

    links = re.findall(r"\]\(([^)\s]+)\)", markdown)
    links.extend(re.findall(r'<(?:a|img)\b[^>]*?\b(?:href|src)="([^"]+)"', markdown))
    if filename == "README.pypi.md":
        project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]
        assert project["readme"] == filename
        assert project["version"] == osl.__version__
        links.extend(project["urls"].values())
        images = re.findall(r"!\[[^\]]+\]\(([^)]+)\)", markdown)
        assert images and all(url.startswith(f"{RAW}/{TAG}/") for url in images)
        links = [release_target(link) for link in links]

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
