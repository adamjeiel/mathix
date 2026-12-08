# SPDX-License-Identifier: GPL-3.0-only
"""Markdown helpers of the editor, free of Qt: line scanning for the highlighter, bold and
italic toggling, and the in-app Markdown cheat sheet.

The Markdown files on disk stay the source of truth (docs/decisions/0001): nothing here
builds a second copy of a note's structure.
"""
