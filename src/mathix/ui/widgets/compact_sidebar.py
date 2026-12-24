# SPDX-License-Identifier: GPL-3.0-only
"""Compact sidebar: a sidebar that floats over the editor, like Zen Browser's compact mode.

* The sidebar is hidden and the editor uses the whole width.
* Touching the left edge of the window slides the sidebar in (floating over the
  editor, the text does not move).
* It stays while the mouse is over it, or while a menu/dialog opened from it is
  open, and slides out shortly after the mouse leaves or when you type.
* Ctrl+\\ (wired by the main window) shows or hides it from the keyboard.
* Dragging its right edge makes it wider or narrower; the width is remembered by the window.
"""

from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QPoint,
    QPropertyAnimation,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QEnterEvent, QMouseEvent, QResizeEvent
from PySide6.QtWidgets import QApplication, QHBoxLayout, QWidget

from mathix.i18n import tr
from mathix.platform.settings import LIMITS
from mathix.ui.themes.active import active_tokens
from mathix.ui.widgets.motion import soft_shadow

SIDEBAR_WIDTH = 280  # pixels, the default width
# Narrower than the minimum and the buttons at the bottom get cut (same limits as the setting).
MIN_SIDEBAR_WIDTH, MAX_SIDEBAR_WIDTH = LIMITS["sidebar_width"]
HANDLE_WIDTH = 6  # the strip on the sidebar's right edge that is dragged to resize it
TRIGGER_WIDTH = 24  # invisible strip on the left edge that reveals the sidebar
REVEAL_DELAY_MS = 120  # the mouse must rest on the edge this long (avoids accidents)
HIDE_DELAY_MS = 600  # how long after the mouse leaves before sliding out
STAY_CHECK_MS = 300  # re-check interval while a menu or dialog is open
ANIMATION_MS = 140


class _EdgeTrigger(QWidget):
    """Invisible strip on the left edge. Tells when the mouse touches it."""

    entered = Signal()

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setMouseTracking(True)

    def enterEvent(self, event: QEnterEvent) -> None:
        self.entered.emit()
        super().enterEvent(event)


class _ResizeHandle(QWidget):
    """A thin strip on the sidebar's right edge: drag it left or right to resize the sidebar.

    It shows a resize cursor and lights up when the pointer is over it, so the user can
    find it without being told. It only reports where the pointer is (``dragged``, in the
    host's coordinates); the host decides the width.
    """

    dragged = Signal(int)  # x of the pointer inside the host while dragging
    released = Signal()  # the drag ended: a good time to remember the width

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.SplitHCursor)
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setObjectName("sidebarHandle")
        self._dragging = False
        self.refresh_theme()

    def refresh_theme(self) -> None:
        """Hint color from the theme: invisible at rest, the accent while hovered or dragged."""
        tokens = active_tokens()
        self.setStyleSheet(
            "#sidebarHandle { background: transparent; }"
            f" #sidebarHandle:hover {{ background-color: {tokens.border}; }}"
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._dragging:
            parent = self.parentWidget()
            if parent is not None:
                self.dragged.emit(parent.mapFromGlobal(event.globalPosition().toPoint()).x())
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._dragging:
            self._dragging = False
            self.released.emit()
            event.accept()


class CompactSidebarHost(QWidget):
    """Shows ``content`` (the editor) full width and floats ``sidebar`` over its left edge."""

    width_changed = Signal(int)  # the user finished dragging the edge: the new width

    def __init__(self, content: QWidget, sidebar: QWidget, parent: QWidget | None = None) -> None:
        """Put the sidebar over the content and prepare its animation and timers."""
        super().__init__(parent)
        self._sidebar = sidebar
        self._shown = False
        self._animated = True
        self._pinned = False  # True: always visible, next to the editor
        self._hide_delay_ms = HIDE_DELAY_MS
        self._width = SIDEBAR_WIDTH

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.addWidget(content)

        # The sidebar is NOT in the layout: it is a free-floating child on top.
        sidebar.setParent(self)
        sidebar.setObjectName("compactSidebar")
        sidebar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        sidebar.setAutoFillBackground(True)  # opaque, so editor text never shows through
        self.refresh_theme()
        sidebar.setGeometry(-self._width, 0, self._width, self.height())
        sidebar.hide()
        sidebar.installEventFilter(self)

        self._trigger = _EdgeTrigger(self)
        self._trigger.setGeometry(0, 0, TRIGGER_WIDTH, self.height())
        self._trigger.entered.connect(self._on_edge_touched)
        self._trigger.raise_()

        # The resize handle sits on the sidebar's right edge, above everything else.
        self._handle = _ResizeHandle(self)
        self._handle.dragged.connect(self._on_handle_dragged)
        self._handle.released.connect(lambda: self.width_changed.emit(self._width))
        self._handle.setToolTip(tr("sidebar.resize_tip"))
        self._handle.hide()

        self._reveal_timer = QTimer(self)
        self._reveal_timer.setSingleShot(True)
        self._reveal_timer.timeout.connect(self._reveal_if_still_on_edge)
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._hide_if_nobody_is_using_it)

        soft_shadow(sidebar, blur=30, offset=6, alpha=110)  # it floats above the page
        self._animation = QPropertyAnimation(sidebar, b"pos", self)
        self._animation.setDuration(ANIMATION_MS)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.finished.connect(self._on_animation_finished)

    # -----------------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------------

    def is_sidebar_shown(self) -> bool:
        """True while the sidebar is (or is sliding to be) visible."""
        return self._shown

    def sidebar_width(self) -> int:
        """The width of the sidebar in pixels."""
        return self._width

    def set_sidebar_width(self, width: int) -> None:
        """Set the sidebar width (kept between the minimum and maximum) and redraw."""
        width = max(MIN_SIDEBAR_WIDTH, min(MAX_SIDEBAR_WIDTH, width))
        if width == self._width:
            return
        self._width = width
        if self._pinned:  # next to the editor: the editor makes room for it
            self._layout.setContentsMargins(width, 0, 0, 0)
        self._place_sidebar()

    def set_animated(self, animated: bool) -> None:
        """Turn the slide animation on or off (tests turn it off)."""
        self._animated = animated

    def show_sidebar(self, *, animated: bool = True) -> None:
        """Slide the sidebar in over the editor."""
        self._reveal_timer.stop()
        self._hide_timer.stop()
        if self._shown:
            return
        self._shown = True
        self._sidebar.show()
        self._sidebar.raise_()
        self._move_sidebar_to(0, animated=animated)

    def set_compact(self, compact: bool) -> None:
        """Compact: floats and hides itself. Not compact: always visible beside the editor."""
        self._pinned = not compact
        if self._pinned:
            self._sidebar.setGraphicsEffect(None)  # type: ignore[arg-type]  # pinned: no shadow
        else:
            soft_shadow(self._sidebar, blur=30, offset=6, alpha=110)
        self._layout.setContentsMargins(self._width if self._pinned else 0, 0, 0, 0)
        if self._pinned:
            self.show_sidebar(animated=False)
        else:
            self.request_hide()

    def set_hide_delay(self, milliseconds: int) -> None:
        """How long after the mouse leaves before the sidebar slides out."""
        self._hide_delay_ms = milliseconds

    def hide_sidebar(self, *, animated: bool = True) -> None:
        """Slide the sidebar out."""
        self._reveal_timer.stop()
        self._hide_timer.stop()
        if not self._shown or self._pinned:
            return
        self._shown = False
        self._move_sidebar_to(-self._width, animated=animated)

    def toggle_sidebar(self) -> None:
        """Show it if hidden, hide it if shown (keyboard shortcut)."""
        if self._shown:
            self.hide_sidebar()
        else:
            self.show_sidebar()

    def request_hide(self, delay_ms: int | None = None) -> None:
        """Hide after ``delay_ms``, unless the mouse is on the sidebar or a menu is open."""
        if self._shown and not self._pinned:
            self._hide_timer.start(self._hide_delay_ms if delay_ms is None else delay_ms)

    # -----------------------------------------------------------------------
    # Internals
    # -----------------------------------------------------------------------

    def _move_sidebar_to(self, x: int, *, animated: bool) -> None:
        self._animation.stop()
        target = QPoint(x, 0)
        if animated and self._animated:
            self._animation.setStartValue(self._sidebar.pos())
            self._animation.setEndValue(target)
            self._animation.start()
        else:
            self._sidebar.move(target)
            self._on_animation_finished()

    def _on_animation_finished(self) -> None:
        if not self._shown:
            self._sidebar.hide()
        self._place_handle()

    def _place_sidebar(self) -> None:
        """Put the sidebar and its handle where the current width and state say."""
        x = 0 if self._shown else -self._width
        self._sidebar.setGeometry(x, 0, self._width, self.height())
        self._place_handle()

    def _place_handle(self) -> None:
        """The handle straddles the sidebar's right edge, and only exists while it is shown."""
        visible = self._shown and self._sidebar.isVisible()
        self._handle.setVisible(visible)
        if visible:
            left = self._sidebar.x() + self._sidebar.width() - HANDLE_WIDTH // 2
            self._handle.setGeometry(left, 0, HANDLE_WIDTH, self.height())
            self._handle.raise_()

    def _on_handle_dragged(self, x: int) -> None:
        """The pointer moved while dragging: the sidebar's right edge follows it."""
        self.set_sidebar_width(x)
        self._hide_timer.stop()  # the mouse is busy resizing: never slide out under it

    def _on_edge_touched(self) -> None:
        if not self._shown:
            self._reveal_timer.start(REVEAL_DELAY_MS)

    def _reveal_if_still_on_edge(self) -> None:
        if self._trigger.underMouse():
            self.show_sidebar()

    @staticmethod
    def _menu_or_dialog_open() -> bool:
        return (
            QApplication.activePopupWidget() is not None
            or QApplication.activeModalWidget() is not None
        )

    def _hide_if_nobody_is_using_it(self) -> None:
        if self._menu_or_dialog_open():
            # A context menu or dialog from the sidebar is open: look again soon.
            self._hide_timer.start(STAY_CHECK_MS)
            return
        if self._sidebar.underMouse():
            return  # the mouse leaving will start the timer again
        self.hide_sidebar()

    def refresh_theme(self) -> None:
        """Repaint the floating sidebar with the colors of the theme on screen."""
        tokens = active_tokens()
        self._sidebar.setStyleSheet(
            f"#compactSidebar {{ background-color: {tokens.chrome};"
            f" border-right: 1px solid {tokens.border}; }}"
        )
        if hasattr(self, "_handle"):
            self._handle.refresh_theme()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._sidebar:
            if event.type() == QEvent.Type.Enter:
                self._hide_timer.stop()
            elif event.type() == QEvent.Type.Leave:
                self.request_hide()
        return bool(super().eventFilter(watched, event))

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._trigger.setGeometry(0, 0, TRIGGER_WIDTH, self.height())
        self._place_sidebar()
