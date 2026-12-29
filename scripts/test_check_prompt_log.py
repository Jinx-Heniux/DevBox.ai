"""Tests for scripts/check_prompt_log.py. Run with `make spec-check`."""

from __future__ import annotations

import unittest

import check_prompt_log

TEMPLATE = "# Prompt Log\n\n`````markdown\n### Turn N\n\n````text\n…\n````\n`````\n\n"


def entry(*prompts: str) -> str:
    turns = [f"### Turn {n} — 10:0{n} CET — t\n\n{p}\n" for n, p in enumerate(prompts, 1)]
    return TEMPLATE + "## #001 — An entry\n\n" + "\n".join(turns)


def block(prompt: str, ticks: int = 4) -> str:
    return f"{'`' * ticks}text\n{prompt}\n{'`' * ticks}"


class CheckPromptLogTest(unittest.TestCase):
    def test_plain_prompts_pass(self) -> None:
        log = entry(block("do X"), block("with ```py\ncode\n``` inside"))
        self.assertEqual(check_prompt_log.check_text(log), [])

    def test_a_longer_wrapper_holds_a_long_fence(self) -> None:
        log = entry(block("example:\n`````\nAdd `make check`\n`````", ticks=6), block("next"))
        self.assertEqual(check_prompt_log.check_text(log), [])

    def test_a_longer_fence_inside_the_prompt_is_found(self) -> None:  # the #039 case
        log = entry(block("example:\n`````\nAdd `make check`\n`````"), block("next"))
        problems = check_prompt_log.check_text(log)
        self.assertTrue(any("closed by 5" in p for p in problems), problems)
        self.assertTrue(any("never closes" in p for p in problems), problems)

    def test_a_fence_as_long_as_the_wrapper_is_found(self) -> None:
        log = entry(block("example:\n````\nbody\n````\nend"), block("next"))
        problems = check_prompt_log.check_text(log)
        self.assertTrue(any("no `text`" in p for p in problems), problems)

    def test_an_unclosed_block_is_found(self) -> None:
        log = entry("````text\nnever closed")
        self.assertIn("never closes", " ".join(check_prompt_log.check_text(log)))

    def test_the_template_above_the_first_entry_is_not_checked(self) -> None:
        self.assertEqual(check_prompt_log.check_text(TEMPLATE + "```\nloose\n```\n"), [])


if __name__ == "__main__":
    unittest.main()
