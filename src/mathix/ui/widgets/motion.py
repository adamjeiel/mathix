# SPDX-License-Identifier: GPL-3.0-only
"""Small, calm animations used across the interface, with one switch to turn them all off.

Everything here is short (about a fifth of a second) and eases out, so the interface feels
smooth without ever making the user wait. ``set_motion_enabled(False)`` (the "Smooth
animations" setting) makes every helper do its change at once instead, which is also what the
tests use. Temporary graphics effects are always removed when an animation ends.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEasingCurve, QObject, QVariantAnimation
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QStackedWidget,
    QWidget,
)

FAST_MS = 120  # hover and press feedback
NORMAL_MS = 180  # fades and slides

_enabled = True


def set_motion_enabled(enabled: bool) -> None:
    """Turn the animations on or off for the whole application."""
    global _enabled  # noqa: PLW0603 - one switch for the whole application
    _enabled = enabled


def motion_enabled() -> bool:
    """``True`` while animations are on."""
    return _enabled


def _animation(owner: QObject, start: float, end: float, ms: int) -> QVariantAnimation:
    animation = QVariantAnimation(owner)
    animation.setStartValue(start)
    animation.setEndValue(end)
    animation.setDuration(ms)
    animation.setEasingCurve(QEasingCurve.Type.OutCubic)
    return animation


def fade_in(widget: QWidget, ms: int = NORMAL_MS) -> None:
    """Make ``widget`` appear gradually (it must already be shown or about to be)."""
    if not _enabled:
        return
    old = widget.property("_fade")
    if isinstance(old, QVariantAnimation):
        old.stop()
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0.0)
    widget.setGraphicsEffect(effect)
    animation = _animation(widget, 0.0, 1.0, ms)
    animation.valueChanged.connect(lambda value: effect.setOpacity(float(value)))
    animation.finished.connect(lambda: _drop_effect(widget, effect))
    widget.setProperty("_fade", animation)
    animation.start()


def fade_out(widget: QWidget, then: Callable[[], None], ms: int = NORMAL_MS) -> None:
    """Make ``widget`` disappear gradually, then call ``then`` (for example ``widget.hide``)."""
    if not _enabled:
        then()
        return
    old = widget.property("_fade")
    if isinstance(old, QVariantAnimation):
        old.stop()
    effect = QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(effect)
    animation = _animation(widget, 1.0, 0.0, ms)
    animation.valueChanged.connect(lambda value: effect.setOpacity(float(value)))

    def done() -> None:
        then()
        _drop_effect(widget, effect)

    animation.finished.connect(done)
    widget.setProperty("_fade", animation)
    animation.start()


def _drop_effect(widget: QWidget, effect: QGraphicsOpacityEffect) -> None:
    if widget.graphicsEffect() is effect:
        widget.setGraphicsEffect(None)  # type: ignore[arg-type]


def soft_shadow(
    widget: QWidget, *, blur: int = 28, offset: int = 4, alpha: int = 90
) -> QGraphicsDropShadowEffect:
    """Give a floating card or panel a subtle, soft shadow (below and slightly to the right)."""
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setOffset(offset // 2, offset)
    shadow.setColor(QColor(0, 0, 0, alpha))
    widget.setGraphicsEffect(shadow)
    return shadow


class FadeStackedWidget(QStackedWidget):
    """A stack of pages that fades the new page in when the current one changes."""

    def setCurrentIndex(self, index: int) -> None:
        changed = index != self.currentIndex()
        super().setCurrentIndex(index)
        page = self.currentWidget()
        if changed and page is not None and self.isVisible():
            fade_in(page, FAST_MS + 40)


def fade_window_in(window: QWidget, ms: int = NORMAL_MS) -> None:
    """Fade a window (a dialog, usually) in when it opens."""
    if not _enabled:
        return
    window.setWindowOpacity(0.0)
    animation = _animation(window, 0.0, 1.0, ms)
    animation.valueChanged.connect(lambda value: window.setWindowOpacity(float(value)))
    animation.finished.connect(lambda: window.setWindowOpacity(1.0))
    window.setProperty("_window_fade", animation)
    animation.start()
