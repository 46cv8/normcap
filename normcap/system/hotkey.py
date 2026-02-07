"""Optional global hotkey support."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from PySide6 import QtCore

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class HotkeyConfig:
    sequence: str


class GlobalHotkeyManager(QtCore.QObject):
    """Registers a global hotkey if an optional backend is available."""

    triggered = QtCore.Signal()

    def __init__(self, config: HotkeyConfig) -> None:
        super().__init__()
        self._config = config
        self._listener = None

    def start(self) -> bool:
        hotkey = _to_pynput_hotkey(self._config.sequence)
        if not hotkey:
            logger.warning("Invalid hotkey sequence: '%s'", self._config.sequence)
            return False

        try:
            from pynput import keyboard  # type: ignore
        except ModuleNotFoundError:
            logger.info(
                "Global hotkey disabled. Install 'pynput' to enable it."
            )
            return False

        try:
            self._listener = keyboard.GlobalHotKeys({hotkey: self._emit_triggered})
            self._listener.start()
            logger.info("Registered global hotkey: %s", self._config.sequence)
            return True
        except Exception:
            logger.exception("Failed to register global hotkey.")
            return False

    def stop(self) -> None:
        if self._listener:
            try:
                self._listener.stop()
            except Exception:
                logger.exception("Failed to stop global hotkey listener.")
            self._listener = None

    def _emit_triggered(self) -> None:
        logger.info("Translation hotkey triggered.")
        self.triggered.emit()


def _to_pynput_hotkey(sequence: str) -> str | None:
    """Convert a human-friendly hotkey string to pynput format."""
    if not sequence:
        return None

    normalized = sequence.replace(" ", "").lower()
    parts = [p for p in normalized.split("+") if p]
    if not parts:
        return None

    modifier_map = {
        "ctrl": "<ctrl>",
        "control": "<ctrl>",
        "shift": "<shift>",
        "alt": "<alt>",
        "option": "<alt>",
        "cmd": "<cmd>",
        "command": "<cmd>",
        "meta": "<cmd>",
        "super": "<cmd>",
    }

    converted: list[str] = []
    for part in parts:
        converted.append(modifier_map.get(part, part))

    if not any(p.startswith("<") for p in converted):
        return None

    return "+".join(converted)
