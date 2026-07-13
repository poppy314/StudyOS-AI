"""Text reader that emits single-word selections."""

from __future__ import annotations

import re

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import QTextBrowser


WORD_PATTERN = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]+(?:['’-][A-Za-zÀ-ÖØ-öø-ÿ]+)*")


class SelectableTextBrowser(QTextBrowser):
    """Emit a word after the user finishes selecting it with the mouse."""

    word_selected = pyqtSignal(str)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        super().mouseReleaseEvent(event)
        selected_text = self.textCursor().selectedText().strip()
        if WORD_PATTERN.fullmatch(selected_text):
            self.word_selected.emit(selected_text)
