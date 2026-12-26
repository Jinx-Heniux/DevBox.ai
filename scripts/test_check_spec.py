"""Tests for scripts/check_spec.py. Run with `make spec-check`."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import check_spec

GOOD_SPEC = """# Spec

## 0. How to read this

### 0.1 Index of spec files

| § | File |
|---|---|
| §1.2 | [`specs/product.md`](./specs/product.md) |
| §3 | [`specs/security.md`](./specs/security.md) |

**Rules**

## 1. The product

### 1.1 What it is

See [changes](./changes/).
"""

GOOD_PRODUCT = """# Product

## 1. The product — background

### 1.2 Problem

Read [`SPEC.md`](../SPEC.md).
"""

GOOD_SECURITY = """# Security

## 3. Security requirements

| ID | Requirement |
|---|---|
| SEC-1 | Sign-in |
| **SEC-2** | Sessions |

```text
## 3. inside a fence is not a heading
| SEC-1 | inside a fence is not a row |
```
"""


class CheckSpecTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "docs" / "specs").mkdir(parents=True)
        (self.root / "docs" / "changes").mkdir()
        self.write("SPEC.md", GOOD_SPEC)
        self.write("specs/product.md", GOOD_PRODUCT)
        self.write("specs/security.md", GOOD_SECURITY)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write(self, name: str, text: str) -> None:
        (self.root / "docs" / name).write_text(text, encoding="utf-8")

    def problems(self) -> list[str]:
        return check_spec.check(self.root)

    def test_consistent_spec_passes(self) -> None:
        self.assertEqual(self.problems(), [])

    def test_area_file_missing_from_index(self) -> None:
        self.write("specs/api.md", "# API\n\n## 13. API\n")
        self.assertEqual(self.problems(), ["docs/SPEC.md §0.1: ./specs/api.md is not in the index"])

    def test_index_links_missing_file(self) -> None:
        (self.root / "docs" / "specs" / "security.md").unlink()
        problems = self.problems()
        self.assertIn(
            "docs/SPEC.md §0.1: links ./specs/security.md, which does not exist", problems
        )
        self.assertIn("docs/SPEC.md: broken link ./specs/security.md", problems)

    def test_missing_index_heading(self) -> None:
        self.write("SPEC.md", GOOD_SPEC.replace("### 0.1 Index of spec files", "### 0.1 Files"))
        self.assertIn("docs/SPEC.md: no '### 0.1 Index of spec files' section", self.problems())

    def test_requirement_defined_twice(self) -> None:
        self.write("specs/product.md", GOOD_PRODUCT + "\n| SEC-2 | Copied row |\n")
        self.assertEqual(
            self.problems(),
            ["Requirement SEC-2 is defined in more than one place: product.md, security.md"],
        )

    def test_requirement_mentioned_in_text_is_not_a_definition(self) -> None:
        self.write("specs/product.md", GOOD_PRODUCT + "\nSee SEC-1 and | the SEC-2 rule |.\n")
        self.assertEqual(self.problems(), [])

    def test_section_defined_twice(self) -> None:
        self.write("specs/product.md", GOOD_PRODUCT + "\n### 3 Security again\n")
        self.assertEqual(
            self.problems(),
            ["Section 3 is defined in more than one place: product.md, security.md"],
        )

    def test_subsection_defined_twice(self) -> None:
        self.write("specs/security.md", GOOD_SECURITY + "\n### 1.2 Problem again\n")
        self.assertEqual(
            self.problems(),
            ["Section 1.2 is defined in more than one place: product.md, security.md"],
        )

    def test_section_one_may_be_shared(self) -> None:
        self.assertEqual(check_spec.SHARED_SECTIONS, {"1": {"SPEC.md", "product.md"}})
        self.assertEqual(self.problems(), [])

    def test_section_one_only_in_spec_and_product(self) -> None:
        self.write("specs/security.md", GOOD_SECURITY + "\n## 1. The product again\n")
        self.assertEqual(
            self.problems(),
            ["Section 1 is defined in more than one place: SPEC.md, product.md, security.md"],
        )

    def test_index_link_without_dot_slash_counts(self) -> None:
        self.write("SPEC.md", GOOD_SPEC.replace("](./specs/security.md)", "](specs/security.md)"))
        self.assertEqual(self.problems(), [])

    def test_index_link_outside_the_table_does_not_count(self) -> None:
        self.write("specs/api.md", "# API\n\n## 13. API\n")
        self.write("SPEC.md", GOOD_SPEC.replace("**Rules**", "**Rules** see [api](./specs/api.md)"))
        self.assertEqual(self.problems(), ["docs/SPEC.md §0.1: ./specs/api.md is not in the index"])

    def test_broken_relative_link(self) -> None:
        self.write("specs/product.md", GOOD_PRODUCT + "\n[gone](../changes/999-none/INTENT.md)\n")
        self.assertEqual(
            self.problems(), ["docs/specs/product.md: broken link ../changes/999-none/INTENT.md"]
        )

    def test_broken_link_with_title_or_angle_brackets(self) -> None:
        self.write(
            "specs/product.md", GOOD_PRODUCT + '\n[a](../gone.md "title") [b](<../also gone.md>)\n'
        )
        self.assertEqual(
            self.problems(),
            [
                "docs/specs/product.md: broken link ../gone.md",
                "docs/specs/product.md: broken link ../also gone.md",
            ],
        )

    def test_good_link_in_angle_brackets_passes(self) -> None:
        self.write("specs/product.md", GOOD_PRODUCT + "\n[spec](<../SPEC.md>)\n")
        self.assertEqual(self.problems(), [])

    def test_link_in_inline_code_is_ignored(self) -> None:
        self.write("specs/product.md", GOOD_PRODUCT + "\nWrite `[x](./missing.md)` like this.\n")
        self.assertEqual(self.problems(), [])

    def test_external_links_and_anchors_are_ignored(self) -> None:
        self.write(
            "specs/product.md",
            GOOD_PRODUCT
            + "\n[web](https://example.org/x) [mail](mailto:a@b.c) [here](../SPEC.md#0-how)\n",
        )
        self.assertEqual(self.problems(), [])

    def test_not_run_from_repository_root(self) -> None:
        (self.root / "docs" / "SPEC.md").unlink()
        self.assertEqual(self.problems(), ["docs/SPEC.md not found; run from the repository root"])


class RealSpecTest(unittest.TestCase):
    def test_repository_spec_passes(self) -> None:
        root = Path(__file__).resolve().parent.parent
        self.assertEqual(check_spec.check(root), [])


if __name__ == "__main__":
    unittest.main()
