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
    retranslate_requested = QtCore.Signal(str)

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
        self._scroll: QtWidgets.QScrollArea | None = None
        self._original_edit: QtWidgets.QTextEdit | None = None
        self._translated_view: QtWidgets.QTextEdit | None = None
        self._retranslate_button: QtWidgets.QPushButton | None = None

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
            QLabel, QTextEdit {{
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
            QTextEdit#translation_original, QTextEdit#translation_translated {{
                background: rgba(0, 0, 0, 0);
                border: 1px solid rgba(255, 255, 255, 40);
                border-radius: 4px;
                padding: 6px;
            }}
            QPushButton#translation_retranslate {{
                background-color: rgba(255, 255, 255, 40);
                color: white;
                border: 1px solid rgba(255, 255, 255, 80);
                border-radius: 4px;
                padding: 4px 10px;
            }}
            QPushButton#translation_retranslate:hover {{
                background-color: rgba(255, 255, 255, 80);
            }}
            QScrollArea#translation_scroll {{
                background: transparent;
            }}
            """
        )
        self._panel.setAttribute(
            QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents, False
        )

        self._scroll = QtWidgets.QScrollArea(self)
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(
            QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self._scroll.setVerticalScrollBarPolicy(
            QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self._scroll.setStyleSheet("QScrollArea { background: transparent; }")
        self._scroll.setWidget(self._panel)
        self._scroll.setAttribute(
            QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents, False
        )
        self._scroll.setObjectName("translation_scroll")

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

        self._original_edit = QtWidgets.QTextEdit()
        self._original_edit.setObjectName("translation_original")
        self._original_edit.setPlainText(self._content.original_text)
        self._original_edit.setFont(self._body_font())
        self._original_edit.setLineWrapMode(QtWidgets.QTextEdit.LineWrapMode.WidgetWidth)
        self._original_edit.setHorizontalScrollBarPolicy(
            QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self._original_edit.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding,
            QtWidgets.QSizePolicy.Policy.MinimumExpanding,
        )
        self._original_edit.textChanged.connect(self._on_original_text_changed)
        panel_layout.addWidget(self._original_edit)

        translated_title = QtWidgets.QLabel(_("Translated"))
        translated_title.setFont(self._subtitle_font())
        panel_layout.addWidget(translated_title)

        self._translated_view = QtWidgets.QTextEdit()
        self._translated_view.setObjectName("translation_translated")
        self._translated_view.setPlainText(self._content.translated_text)
        self._translated_view.setFont(self._body_font())
        self._translated_view.setReadOnly(True)
        self._translated_view.setTextInteractionFlags(
            QtCore.Qt.TextInteractionFlag.TextSelectableByMouse
            | QtCore.Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
        self._translated_view.setLineWrapMode(
            QtWidgets.QTextEdit.LineWrapMode.WidgetWidth
        )
        self._translated_view.setHorizontalScrollBarPolicy(
            QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self._translated_view.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding,
            QtWidgets.QSizePolicy.Policy.MinimumExpanding,
        )
        panel_layout.addWidget(self._translated_view)

        action_row = QtWidgets.QHBoxLayout()
        action_row.addStretch(1)
        self._retranslate_button = QtWidgets.QPushButton(_("Retranslate"))
        self._retranslate_button.setObjectName("translation_retranslate")
        self._retranslate_button.clicked.connect(self._emit_retranslate)
        self._retranslate_button.setVisible(False)
        action_row.addWidget(self._retranslate_button)
        panel_layout.addLayout(action_row)

        panel_width = self._panel_width()
        self._panel.setFixedWidth(panel_width)
        self._panel.adjustSize()
        size_hint = self._panel.sizeHint()
        if size_hint.width() != panel_width:
            size_hint.setWidth(panel_width)
        self._apply_panel_size(size_hint)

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

        if self._scroll:
            self._scroll.resize(panel_width, panel_height)
            self._scroll.move(relative_x, relative_y)

    def _apply_panel_size(self, size: QtCore.QSize) -> None:
        available_height = self._screen.height - 24
        desired_height = size.height()
        final_height = min(available_height, desired_height)
        panel_size = QtCore.QSize(size.width(), final_height)
        self._position_panel(panel_size)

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

    def set_translated_text(self, text: str) -> None:
        if self._translated_view:
            self._translated_view.setPlainText(text)
            self._translated_view.setFont(self._body_font())
        if self._retranslate_button:
            self._retranslate_button.setVisible(False)
        if self._panel:
            self._panel.adjustSize()
            size_hint = self._panel.sizeHint()
            size_hint.setWidth(self._panel.width())
            self._apply_panel_size(size_hint)

    def get_original_text(self) -> str:
        if not self._original_edit:
            return self._content.original_text
        return self._original_edit.toPlainText()

    def _on_original_text_changed(self) -> None:
        if self._retranslate_button:
            current = self.get_original_text().strip()
            self._retranslate_button.setVisible(
                current != self._content.original_text.strip()
            )
        if self._panel:
            self._panel.adjustSize()
            size_hint = self._panel.sizeHint()
            size_hint.setWidth(self._panel.width())
            self._apply_panel_size(size_hint)

    def _emit_retranslate(self) -> None:
        self.retranslate_requested.emit(self.get_original_text())

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        super().mousePressEvent(event)
        if self._panel and self._panel.geometry().contains(event.pos()):
            return
        self.close()

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:  # noqa: N802
        self.closed.emit()
        super().closeEvent(event)
