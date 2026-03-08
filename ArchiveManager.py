#!/usr/bin/env python3
import sys

from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QApplication

from app.main_window import UnzipGUI


def enable_windows_dpi_awareness():
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def main():
    enable_windows_dpi_awareness()
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 9))

    window = UnzipGUI()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
