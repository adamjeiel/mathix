# SPDX-License-Identifier: GPL-3.0-only
"""Editor layer for Mathix.

This package owns the native Markdown editing experience: the text widget, the
Markdown helpers, the rendering bridge, and autosave coordination. It depends on
the platform layer for safe file writes but never embeds a web engine.
"""
