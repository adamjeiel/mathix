# SPDX-License-Identifier: GPL-3.0-only
"""Tests for the bold/italic toggle rules (pure logic, no Qt)."""

from __future__ import annotations

import unittest

from mathix.editor.markdown.emphasis import EmphasisPlan, plan_emphasis


class TestPlanEmphasis(unittest.TestCase):
    def test_plain_text_gets_markers(self) -> None:
        self.assertEqual(plan_emphasis(0, 0, bold=True), EmphasisPlan(remove=False, count=2))
        self.assertEqual(plan_emphasis(0, 0, bold=False), EmphasisPlan(remove=False, count=1))

    def test_toggle_off(self) -> None:
        self.assertEqual(plan_emphasis(2, 2, bold=True), EmphasisPlan(remove=True, count=2))
        self.assertEqual(plan_emphasis(1, 1, bold=False), EmphasisPlan(remove=True, count=1))

    def test_italic_on_bold_adds_italic(self) -> None:
        # **text** + Ctrl+I -> ***text***, not a removal
        self.assertEqual(plan_emphasis(2, 2, bold=False), EmphasisPlan(remove=False, count=1))

    def test_bold_on_italic_adds_bold(self) -> None:
        self.assertEqual(plan_emphasis(1, 1, bold=True), EmphasisPlan(remove=False, count=2))

    def test_bold_italic_can_remove_either(self) -> None:
        self.assertEqual(plan_emphasis(3, 3, bold=True), EmphasisPlan(remove=True, count=2))
        self.assertEqual(plan_emphasis(3, 3, bold=False), EmphasisPlan(remove=True, count=1))

    def test_one_sided_stars_do_not_count(self) -> None:
        # e.g. a list bullet "* " before the selection: nothing after it
        self.assertEqual(plan_emphasis(1, 0, bold=False), EmphasisPlan(remove=False, count=1))
        self.assertEqual(plan_emphasis(0, 2, bold=True), EmphasisPlan(remove=False, count=2))


if __name__ == "__main__":
    unittest.main()
