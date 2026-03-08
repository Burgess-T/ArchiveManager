from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QPushButton

from .theme import Theme


class CardWidget(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("CardWidget")
        self.setFrameShape(QFrame.NoFrame)


class StyledButton(QPushButton):
    def __init__(self, text, kind="primary", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.kind = kind
        self.setMinimumHeight(38)
        self.refresh_style(enabled=True)

    def setEnabled(self, enabled):
        super().setEnabled(enabled)
        self.refresh_style(enabled)

    def refresh_style(self, enabled=True):
        if self.kind == "primary":
            bg = Theme.PRIMARY if enabled else "#9ca3af"
            hover = Theme.PRIMARY_DARK if enabled else "#9ca3af"
            border = bg
            fg = "#ffffff"
            pressed = Theme.PRIMARY_DARK
        elif self.kind == "danger":
            bg = Theme.DANGER if enabled else "#9ca3af"
            hover = "#b91c1c" if enabled else "#9ca3af"
            border = bg
            fg = "#ffffff"
            pressed = "#991b1b"
        else:
            bg = "#ffffff"
            hover = Theme.SURFACE_ALT
            border = Theme.BORDER if enabled else "#cbd5e1"
            fg = Theme.TEXT if enabled else "#94a3b8"
            pressed = "#e5edf7"

        self.setStyleSheet(
            f"""
            QPushButton {{
                background: {bg};
                color: {fg};
                border: 1px solid {border};
                border-radius: 11px;
                padding: 9px 18px;
                font-weight: 700;
                letter-spacing: 0.2px;
            }}
            QPushButton:hover {{
                background: {hover};
            }}
            QPushButton:pressed {{
                background: {pressed};
            }}
            """
        )
