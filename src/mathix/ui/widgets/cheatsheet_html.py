# SPDX-License-Identifier: GPL-3.0-only
"""Turns the Markdown reference into the rich text shown in the Settings window (no Qt).

Qt's rich text supports only a small part of HTML, so the page is a plain table with
inline colors taken from the design tokens.
"""

from __future__ import annotations

from collections.abc import Sequence
from html import escape

from mathix.editor.markdown.cheatsheet import CHEAT_SHEET, CheatSection, intro
from mathix.editor.palette import EditorPalette, palette_for
from mathix.ui.themes.active import active_theme_name, active_tokens, serif_family
from mathix.ui.themes.tokens import Tokens


def _code(text: str, colors: EditorPalette) -> str:
    """Syntax shown the way it is typed: monospace, line breaks kept, nothing interpreted.

    The colors are the editor's math colors, so the page matches what you type.
    """
    body = escape(text).replace("\n", "<br>").replace(" ", "&nbsp;")
    return (
        f'<span style="font-family:monospace; color:{colors.math}; '
        f'background-color:{colors.math_bg};">&nbsp;{body}&nbsp;</span>'
    )


def cheatsheet_html(
    sections: Sequence[CheatSection] = CHEAT_SHEET,
    tokens: Tokens | None = None,
) -> str:
    """The whole reference as one HTML string, in the colors of the theme on screen."""
    tokens = tokens or active_tokens()
    colors = palette_for(active_theme_name())
    parts = [f'<p style="color:{tokens.text_muted};">{escape(intro())}</p>']
    for section in sections:
        parts.append(
            f"<h3 style=\"color:{tokens.title}; font-family:'{serif_family()}'; "
            f'margin-top:18px; margin-bottom:4px;">'
            f"{escape(section.title)}</h3>"
        )
        parts.append('<table width="100%" cellspacing="0" cellpadding="6">')
        for entry in section.entries:
            parts.append(
                "<tr>"
                f'<td width="22%" style="color:{tokens.text_strong};" valign="top">'
                f"{escape(entry.name)}</td>"
                f'<td width="38%" valign="top">{_code(entry.syntax, colors)}</td>'
                f'<td style="color:{tokens.text_muted};" valign="top">{escape(entry.note)}</td>'
                "</tr>"
            )
        parts.append("</table>")
    return "".join(parts)
