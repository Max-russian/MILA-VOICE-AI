from __future__ import annotations

import sounddevice as sd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton,
    QVBoxLayout, QWidget
)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("MILA VOICE AI")
        self.resize(1060, 700)
        self.setMinimumSize(820, 560)
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #101018; color: #eeeef7; font-family: Segoe UI; }
            QFrame#panel { background: #191925; border: 1px solid #303044; border-radius: 14px; }
            QLabel#muted { color: #a4a4b8; }
            QPushButton { background: #7957e8; border: 0; border-radius: 9px; padding: 11px 18px; font-weight: 600; }
            QPushButton:hover { background: #896cf0; }
            QPushButton:disabled { background: #444454; color: #aaa; }
            QComboBox { background: #222233; border: 1px solid #39394d; border-radius: 8px; padding: 9px; }
        """)

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        header = QHBoxLayout()
        brand = QVBoxLayout()
        title = QLabel("<span style='color:#eeeef7'>MILA</span> <span style='color:#a58aff'>VOICE AI</span>")
        title.setTextFormat(Qt.TextFormat.RichText)
        title.setStyleSheet("font-size: 25px; font-weight: 800;")
        subtitle = QLabel("REAL-TIME AI VOICE CONVERSION")
        subtitle.setObjectName("muted")
        brand.addWidget(title)
        brand.addWidget(subtitle)
        header.addLayout(brand)
        header.addStretch()
        self.status = QLabel("●  AI ENGINE NOT CONNECTED")
        self.status.setStyleSheet("color:#e6b45e; font-weight:700;")
        header.addWidget(self.status)
        layout.addLayout(header)

        hero = QFrame()
        hero.setObjectName("panel")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(22, 20, 22, 20)
        hero_layout.addWidget(QLabel("<span style='font-size:18px;font-weight:700'>Voice studio</span>"))
        hero_layout.addWidget(QLabel("Choose an authorized anime-style voice model and audio devices."))

        self.model = QComboBox()
        self.model.addItems(["No model selected — add an RVC model"])
        hero_layout.addWidget(QLabel("VOICE MODEL"))
        hero_layout.addWidget(self.model)

        devices = sd.query_devices()
        inputs = [d for d in devices if d["max_input_channels"] > 0]
        outputs = [d for d in devices if d["max_output_channels"] > 0]
        self.input_device = QComboBox()
        self.output_device = QComboBox()
        for d in inputs:
            self.input_device.addItem(d["name"])
        for d in outputs:
            self.output_device.addItem(d["name"])
        hero_layout.addSpacing(8)
        hero_layout.addWidget(QLabel("MICROPHONE INPUT"))
        hero_layout.addWidget(self.input_device)
        hero_layout.addWidget(QLabel("MONITOR / VIRTUAL CABLE OUTPUT"))
        hero_layout.addWidget(self.output_device)

        row = QHBoxLayout()
        self.start_button = QPushButton("START CONVERSION")
        self.start_button.setEnabled(False)
        self.start_button.setToolTip("Available after the RVC inference backend is connected.")
        row.addWidget(self.start_button)
        self.stop_button = QPushButton("STOP")
        self.stop_button.setEnabled(False)
        row.addWidget(self.stop_button)
        hero_layout.addLayout(row)
        layout.addWidget(hero)

        info = QFrame()
        info.setObjectName("panel")
        info_layout = QVBoxLayout(info)
        info_layout.setContentsMargins(22, 18, 22, 18)
        info_layout.addWidget(QLabel("<span style='font-size:16px;font-weight:700'>Getting ready</span>"))
        info_layout.addWidget(QLabel(
            "The interface foundation is in place. Live AI conversion is disabled until a compatible "
            "RVC backend is integrated; this avoids presenting a simple pitch effect as neural conversion."
        ))
        info_layout.addWidget(QLabel(
            "For Discord and games, install a virtual audio cable and select its playback endpoint "
            "as the output device. In the target app, select the cable's recording endpoint as your microphone."
        ))
        layout.addWidget(info)
        layout.addStretch()

        footer = QLabel("MILA VOICE AI  •  DEVELOPMENT BUILD 0.1.0")
        footer.setObjectName("muted")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(footer)
        self.setCentralWidget(root)
