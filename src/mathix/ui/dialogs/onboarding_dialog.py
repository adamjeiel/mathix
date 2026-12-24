# SPDX-License-Identifier: GPL-3.0-only
"""The welcome window shown once, on the first run.

It introduces Mathix in two lines and asks, with a mandatory Yes / No for each, whether Mathix
may change the text of the user's notes by itself. Nothing is pre-selected, so a "Yes" is always
the user's own choice. "Skip" answers No to everything. Either way the window is not shown again;
the same choices live in Settings > Behavior.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QHBoxLayout,
    QLabel,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from mathix.i18n import tr
from mathix.platform.settings import Settings
from mathix.ui.widgets.buttons import Button
from mathix.ui.widgets.motion import fade_window_in


@dataclass(frozen=True)
class _Question:
    """One permission asked on first run."""

    setting: str  # the Settings field this permission is stored in
    text: str
    hint: str


class OnboardingDialog(QDialog):
    """Ask the first-run permissions. Read the outcome with ``apply_to(settings)``."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build the welcome window with its Yes / No questions."""
        super().__init__(parent)
        self.setWindowTitle(tr("onboarding.title"))
        self.setModal(True)
        self.setMinimumWidth(500)
        self.skipped = False
        self._questions = (
            _Question(
                "auto_align_tables", tr("onboarding.q_tables"), tr("onboarding.q_tables_hint")
            ),
            _Question(
                "relink_images_on_move", tr("onboarding.q_links"), tr("onboarding.q_links_hint")
            ),
        )
        self._groups: dict[str, QButtonGroup] = {}
        self._yes: dict[str, QRadioButton] = {}
        self._no: dict[str, QRadioButton] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 20)
        layout.setSpacing(14)
        title = QLabel(tr("onboarding.title"))
        title.setObjectName("settingsPageTitle")
        layout.addWidget(title)
        layout.addWidget(self._wrapped(tr("onboarding.intro")))
        for question in self._questions:
            layout.addLayout(self._question_block(question))
        footer = self._wrapped(tr("onboarding.footer"))
        footer.setObjectName("settingsHint")
        layout.addWidget(footer)

        self._skip = Button(tr("onboarding.skip"), variant="ghost")
        self._skip.clicked.connect(self._on_skip)
        self._continue = Button(tr("onboarding.continue"), variant="primary")
        self._continue.setDefault(True)
        self._continue.setEnabled(False)  # until every question is answered
        self._continue.clicked.connect(self.accept)
        buttons = QHBoxLayout()
        buttons.addWidget(self._skip)
        buttons.addStretch(1)
        buttons.addWidget(self._continue)
        layout.addLayout(buttons)

    @staticmethod
    def _wrapped(text: str) -> QLabel:
        label = QLabel(text)
        label.setWordWrap(True)
        return label

    def _question_block(self, question: _Question) -> QVBoxLayout:
        """Lay out one question with its hint and the Yes and No choices."""
        block = QVBoxLayout()
        block.setSpacing(4)
        block.addWidget(self._wrapped(question.text))
        hint = self._wrapped(question.hint)
        hint.setObjectName("settingsHint")
        block.addWidget(hint)
        yes = QRadioButton(tr("onboarding.yes"))
        no = QRadioButton(tr("onboarding.no"))
        group = QButtonGroup(self)  # exclusive, and nothing is checked at the start
        group.addButton(yes)
        group.addButton(no)
        group.buttonClicked.connect(self._update_continue)
        row = QHBoxLayout()
        row.addWidget(yes)
        row.addWidget(no)
        row.addStretch(1)
        block.addLayout(row)
        self._groups[question.setting] = group
        self._yes[question.setting] = yes
        self._no[question.setting] = no
        return block

    def _update_continue(self, *_args: object) -> None:
        self._continue.setEnabled(all(self._answered(q.setting) for q in self._questions))

    def _answered(self, setting: str) -> bool:
        return self._yes[setting].isChecked() or self._no[setting].isChecked()

    def _on_skip(self) -> None:
        self.skipped = True
        self.accept()

    def showEvent(self, event) -> None:  # type: ignore[no-untyped-def]
        super().showEvent(event)
        fade_window_in(self)

    def reject(self) -> None:
        """Closing the window counts as skipping: nothing is allowed, and it is not shown again."""
        self.skipped = True
        super().reject()

    def answers(self) -> dict[str, bool]:
        """``{setting: allowed}``; everything is ``False`` when the user skipped."""
        return {
            q.setting: not self.skipped and self._yes[q.setting].isChecked()
            for q in self._questions
        }

    def apply_to(self, settings: Settings) -> Settings:
        """``settings`` with the answers stored and the welcome marked as done."""
        answers: dict[str, Any] = dict(self.answers())
        return replace(settings, onboarding_done=True, **answers)
