#!/usr/bin/env python3
"""Check that the spec files stay consistent with the index in docs/SPEC.md.

Run with `make spec-check` or `python3 scripts/check_spec.py` from any directory. Exits non-zero
and lists every problem found:

1. every file in docs/specs/ is linked from the index in docs/SPEC.md §0.1, and every spec file
   the index links to exists;
2. every requirement ID (FR, NFR, SEC, PRIV, UX) is defined as a table row in exactly one file;
3. no section number (`## n.` or `### n.m`) is defined in more than one file, except `## 1.`,
   which SPEC.md and specs/product.md share;
4. every relative Markdown link in SPEC.md and docs/specs/ points to a file that exists.

Fenced code blocks (at column 0) and inline code spans are ignored. Links are the plain
`[text](target)` form used in this repo, optionally with `<target>` or a title.

Rules from AGENTS.md ("Changes") and docs/SPEC.md §0.1. Standard library only.
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

INDEX_HEADING = "### 0.1 Index of spec files"
SHARED_SECTIONS = {"1": {"SPEC.md", "product.md"}}
REQUIREMENT_ROW = re.compile(r"^\| (?:\*\*)?((?:FR|NFR|SEC|PRIV|UX)-\d+)\b", re.MULTILINE)
SECTION_HEADING = re.compile(r"^#{2,3} (\d+(?:\.\d+)?)\.? ", re.MULTILINE)
LINK = re.compile(
    r"\]\(\s*(?:<([^>#]+)(?:#[^>]*)?>|([^)\s#]+)(?:#[^)\s]*)?)(?:\s+\"[^\"]*\")?\s*\)"
)
FENCE = re.compile(r"^(`{3,}|~{3,}).*?^\1", re.MULTILINE | re.DOTALL)
CODE_SPAN = re.compile(r"(`+)[^`\n].*?\1")
ROOT = Path(__file__).resolve().parent.parent


def prose(text: str) -> str:
    """Text with fenced code blocks and inline code spans removed."""
    return CODE_SPAN.sub("", FENCE.sub("", text))


def link_target(match: re.Match[str]) -> str:
    """The target of a LINK match, without angle brackets."""
    return (match.group(1) or match.group(2)).strip()


def spec_files(docs: Path) -> list[Path]:
    """SPEC.md first, then the area files in docs/specs/ in name order."""
    return [docs / "SPEC.md", *sorted((docs / "specs").glob("*.md"))]


def index_section(spec_text: str) -> str:
    """The text of the §0.1 index, up to the next heading of the same or higher level."""
    start = spec_text.find(INDEX_HEADING)
    if start < 0:
        return ""
    rest = spec_text[start + len(INDEX_HEADING) :]
    end = re.search(r"^#{1,3} ", rest, re.MULTILINE)
    return rest[: end.start()] if end else rest


def check_index(docs: Path) -> list[str]:
    """Every area file is indexed, and every indexed file exists."""
    index = index_section((docs / "SPEC.md").read_text(encoding="utf-8"))
    if not index:
        return [f"docs/SPEC.md: no '{INDEX_HEADING}' section"]
    rows = "\n".join(line for line in index.splitlines() if line.startswith("|"))
    targets = (link_target(m) for m in LINK.finditer(rows))
    indexed = {
        "./specs/" + t.split("specs/", 1)[1]
        for t in targets
        if t.removeprefix("./").startswith("specs/")
    }
    present = {f"./specs/{p.name}" for p in (docs / "specs").glob("*.md")}
    problems = [
        f"docs/SPEC.md §0.1: {name} is not in the index" for name in sorted(present - indexed)
    ]
    problems += [
        f"docs/SPEC.md §0.1: links {name}, which does not exist"
        for name in sorted(indexed - present)
    ]
    return problems


def duplicates(found: dict[str, list[str]], what: str, allowed: dict[str, set[str]]) -> list[str]:
    """One problem per key found in more than one place, unless exactly those places are allowed."""
    return [
        f"{what} {key} is defined in more than one place: {', '.join(where)}"
        for key, where in sorted(found.items())
        if len(where) > 1 and (set(where) != allowed.get(key) or len(where) != len(set(where)))
    ]


def check_definitions(files: list[Path]) -> list[str]:
    """Requirement IDs and section numbers are each defined once across the spec files."""
    ids: dict[str, list[str]] = defaultdict(list)
    sections: dict[str, list[str]] = defaultdict(list)
    for path in files:
        text = prose(path.read_text(encoding="utf-8"))
        for match in REQUIREMENT_ROW.finditer(text):
            ids[match.group(1)].append(path.name)
        for match in SECTION_HEADING.finditer(text):
            sections[match.group(1)].append(path.name)
    return duplicates(ids, "Requirement", {}) + duplicates(sections, "Section", SHARED_SECTIONS)


def check_links(files: list[Path], root: Path) -> list[str]:
    """Every relative link points to a file or folder that exists."""
    problems = []
    for path in files:
        text = prose(path.read_text(encoding="utf-8"))
        for match in LINK.finditer(text):
            target = link_target(match)
            if re.match(r"^[a-z][a-z0-9+.-]*:", target):
                continue
            if not (path.parent / target).exists():
                problems.append(f"{path.relative_to(root)}: broken link {target}")
    return problems


def check(root: Path) -> list[str]:
    """Every problem found in the spec files under root/docs."""
    docs = root / "docs"
    if not (docs / "SPEC.md").is_file():
        return ["docs/SPEC.md not found; run from the repository root"]
    files = spec_files(docs)
    return check_index(docs) + check_definitions(files) + check_links(files, root)


def main() -> int:
    problems = check(ROOT)
    for problem in problems:
        print(f"spec-check: {problem}", file=sys.stderr)
    if problems:
        print(
            f"spec-check: {len(problems)} problem(s); see docs/SPEC.md §0.1 for the rules",
            file=sys.stderr,
        )
        return 1
    print("spec-check: spec files and index agree")
    return 0


if __name__ == "__main__":
    sys.exit(main())
