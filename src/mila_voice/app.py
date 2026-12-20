from __future__ import annotations

import sys
from PySide6.QtWidgets import QApplication
from mila_voice.window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("MILA VOICE AI")
    app.setApplicationVersion("0.3.0")
    app.setOrganizationName("MILA")
    window = MainWindow()
    window.show()
    return app.exec()
