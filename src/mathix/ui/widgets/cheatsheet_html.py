# SPDX-License-Identifier: GPL-3.0-only
"""Turns the Markdown reference into the rich text shown in the Settings window (no Qt).

Qt's rich text supports only a small part of HTML, so the page is a plain table with
inline colors taken from the design tokens.
"""

from __future__ import annotations

from collections.abc import Sequence
from html import escape

from mathix.editor.markdown.cheatsheet import CHEAT_SHEET, CheatSection, intro
from mathix.ui.themes.tokens import GRUVBOX_DARK_TOKENS, Tokens

# The orange used for math and list markers in the editor, so the page matches what you type.
_CODE_COLOR = "#fe8019"
_CODE_BACKGROUND = "#32302f"


def _code(text: str) -> str:
    """Syntax shown the way it is typed: monospace, line breaks kept, nothing interpreted."""
    body = escape(text).replace("\n", "<br>").replace(" ", "&nbsp;")
    return (
        f'<span style="font-family:monospace; color:{_CODE_COLOR}; '
        f'background-color:{_CODE_BACKGROUND};">&nbsp;{body}&nbsp;</span>'
    )


def cheatsheet_html(
    sections: Sequence[CheatSection] = CHEAT_SHEET,
    tokens: Tokens = GRUVBOX_DARK_TOKENS,
) -> str:
    """The whole reference as one HTML string."""
    parts = [f'<p style="color:{tokens.text_muted};">{escape(intro())}</p>']
    for section in sections:
        parts.append(
            f'<h3 style="color:{tokens.accent}; margin-top:18px; margin-bottom:4px;">'
            f"{escape(section.title)}</h3>"
        )
        parts.append('<table width="100%" cellspacing="0" cellpadding="6">')
        for entry in section.entries:
            parts.append(
                "<tr>"
                f'<td width="22%" style="color:{tokens.text_strong};" valign="top">'
                f"{escape(entry.name)}</td>"
                f'<td width="38%" valign="top">{_code(entry.syntax)}</td>'
                f'<td style="color:{tokens.text_muted};" valign="top">{escape(entry.note)}</td>'
                "</tr>"
            )
        parts.append("</table>")
    return "".join(parts)
