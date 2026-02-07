"""Overlay to display OCR + translation results."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6 import QtCore, QtGui, QtWidgets

from normcap.gui.localization import _
from normcap.system.models import Rect, Screen


@dataclass(frozen=True)
class OverlayContent:
    original_text: str
    translated_text: str


class TranslationOverlay(QtWidgets.QWidget):
    """Semi-translucent overlay showing original and translated text."""

    closed = QtCore.Signal()

    def __init__(
        self,
        screen: Screen,
        selection_rect: Rect,
        content: OverlayContent,
        color: str,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent=parent)
        self._screen = screen
        self._selection_rect = selection_rect
        self._content = content
        self._accent = QtGui.QColor(color)

        self._panel: QtWidgets.QFrame | None = None

        self._setup_window()
        self._build_ui()

    def _setup_window(self) -> None:
        self.setWindowFlags(
            QtCore.Qt.WindowType.FramelessWindowHint
            | QtCore.Qt.WindowType.WindowStaysOnTopHint
            | QtCore.Qt.WindowType.Tool
        )
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.setGeometry(*self._screen.geometry)

    def _build_ui(self) -> None:
        self._panel = QtWidgets.QFrame(self)
        self._panel.setObjectName("translation_panel")
        self._panel.setStyleSheet(
            f"""
            QFrame#translation_panel {{
                background-color: rgba(0, 0, 0, 180);
                border: 1px solid {self._accent.name()};
                border-radius: 8px;
            }}
            QLabel {{
                color: white;
            }}
            QPushButton#translation_close {{
                color: white;
                background-color: transparent;
                border: none;
                font-weight: bold;
            }}
            QPushButton#translation_close:hover {{
                color: rgba(255, 255, 255, 180);
            }}
            """
        )
        self._panel.setAttribute(
            QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
        )

        panel_layout = QtWidgets.QVBoxLayout(self._panel)
        panel_layout.setContentsMargins(14, 12, 14, 12)
        panel_layout.setSpacing(8)

        header_row = QtWidgets.QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(6)

        header = QtWidgets.QLabel(_("Translation"))
        header.setFont(self._title_font())
        header_row.addWidget(header)
        header_row.addStretch(1)

        close_button = QtWidgets.QPushButton("×")
        close_button.setObjectName("translation_close")
        close_button.setFixedSize(18, 18)
        close_button.clicked.connect(self.close)
        header_row.addWidget(close_button)
        panel_layout.addLayout(header_row)

        original_title = QtWidgets.QLabel(_("Original"))
        original_title.setFont(self._subtitle_font())
        panel_layout.addWidget(original_title)

        original_label = QtWidgets.QLabel(self._content.original_text)
        original_label.setWordWrap(True)
        original_label.setFont(self._body_font())
        panel_layout.addWidget(original_label)

        translated_title = QtWidgets.QLabel(_("Translated"))
        translated_title.setFont(self._subtitle_font())
        panel_layout.addWidget(translated_title)

        translated_label = QtWidgets.QLabel(self._content.translated_text)
        translated_label.setWordWrap(True)
        translated_label.setFont(self._body_font())
        panel_layout.addWidget(translated_label)

        self._panel.setFixedWidth(self._panel_width())
        self._panel.adjustSize()
        self._position_panel(self._panel.sizeHint())

    def _panel_width(self) -> int:
        screen_width = self._screen.width
        selection_width = self._selection_rect.width
        return max(220, min(selection_width, int(screen_width * 0.9)))

    def _position_panel(self, size: QtCore.QSize) -> None:
        panel_width = size.width()
        panel_height = size.height()
        margin = 12

        screen_left = self._screen.left
        screen_top = self._screen.top
        screen_right = self._screen.right
        screen_bottom = self._screen.bottom

        desired_x = self._selection_rect.left
        desired_y = self._selection_rect.top - panel_height - margin

        if desired_x + panel_width > screen_right - margin:
            desired_x = screen_right - panel_width - margin
        if desired_x < screen_left + margin:
            desired_x = screen_left + margin

        if desired_y < screen_top + margin:
            desired_y = self._selection_rect.bottom + margin
        if desired_y + panel_height > screen_bottom - margin:
            desired_y = screen_bottom - panel_height - margin

        relative_x = desired_x - screen_left
        relative_y = desired_y - screen_top

        self._panel.resize(size)
        self._panel.move(relative_x, relative_y)

    def _base_font_size(self) -> int:
        return max(10, min(24, int(self._selection_rect.height * 0.08)))

    def _title_font(self) -> QtGui.QFont:
        font = QtGui.QFont(QtGui.QFont().family(), self._base_font_size() + 2, 600)
        return font

    def _subtitle_font(self) -> QtGui.QFont:
        font = QtGui.QFont(QtGui.QFont().family(), self._base_font_size(), 600)
        return font

    def _body_font(self) -> QtGui.QFont:
        font = QtGui.QFont(QtGui.QFont().family(), self._base_font_size())
        return font

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        super().mousePressEvent(event)
        self.close()

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:  # noqa: N802
        self.closed.emit()
        super().closeEvent(event)
