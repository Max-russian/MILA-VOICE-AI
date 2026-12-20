from __future__ import annotations

import sounddevice as sd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QMainWindow,
    QPushButton, QStackedWidget, QVBoxLayout, QWidget, QMessageBox
)

STYLE = """
QMainWindow,QWidget{background:#0b0d14;color:#edf0fa;font-family:"Segoe UI";font-size:10pt}
QFrame#sidebar{background:#10131d;border-right:1px solid #252b3d}
QFrame#topbar,QFrame#card{background:#141927;border:1px solid #252d42;border-radius:15px}
QFrame#hero{background:#19162b;border:1px solid #403565;border-radius:18px}
QLabel#brand{font-size:24pt;font-weight:900;color:#f4f1ff}
QLabel#eyebrow{color:#a994f5;font-size:8pt;font-weight:800;letter-spacing:2px}
QLabel#muted{color:#929bb0}
QLabel#section{font-size:15pt;font-weight:750}
QLabel#metric{font-size:20pt;font-weight:850}
QPushButton{background:#22283a;border:1px solid #303952;border-radius:10px;padding:11px 14px;font-weight:650}
QPushButton:hover{background:#303956;border-color:#8065e8}
QPushButton:disabled{color:#6f778a;background:#171b27;border-color:#242a39}
QPushButton#primary{background:#8065e8;border:1px solid #a08cf5;color:white;padding:14px}
QPushButton#primary:hover{background:#927bf0}
QPushButton#nav{text-align:left;padding:13px;background:transparent;border:0;color:#aeb6ca}
QPushButton#nav:checked{background:#27213f;color:#e3dcff;border:1px solid #45386d}
QComboBox{background:#0e1320;border:1px solid #303952;border-radius:9px;padding:11px;min-height:20px}
QComboBox:hover{border-color:#8065e8}
"""

def make_card(title: str, hint: str = ""):
    frame = QFrame()
    frame.setObjectName("card")
    box = QVBoxLayout(frame)
    box.setContentsMargins(18, 16, 18, 16)
    box.setSpacing(9)
    heading = QLabel(title)
    heading.setObjectName("section")
    box.addWidget(heading)
    if hint:
        label = QLabel(hint)
        label.setObjectName("muted")
        label.setWordWrap(True)
        box.addWidget(label)
    return frame, box


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("MILA VOICE AI")
        self.resize(1160, 740)
        self.setMinimumSize(900, 620)
        self.setStyleSheet(STYLE)

        root = QWidget()
        row = QHBoxLayout(root)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(218)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(18, 25, 18, 20)
        logo = QLabel("MILA")
        logo.setObjectName("brand")
        side.addWidget(logo)
        tagline = QLabel("VOICE  /  AI STUDIO")
        tagline.setObjectName("eyebrow")
        side.addWidget(tagline)
        side.addSpacing(28)

        self.nav_buttons = []
        for index, caption in enumerate(("◈   Студия", "⌁   Аудиоустройства", "ⓘ   О программе")):
            button = QPushButton(caption)
            button.setObjectName("nav")
            button.setCheckable(True)
            button.setChecked(index == 0)
            button.clicked.connect(lambda checked=False, i=index: self.navigate(i))
            side.addWidget(button)
            self.nav_buttons.append(button)
        side.addStretch()

        gpu, gpu_box = make_card("ВАША СИСТЕМА", "GeForce GTX 1660 Super\n6 GB VRAM · целевая оптимизация")
        side.addWidget(gpu)
        foot = QLabel("BUILD 0.2.0  •  WINDOWS")
        foot.setObjectName("muted")
        side.addWidget(foot)
        row.addWidget(sidebar)

        content = QWidget()
        main = QVBoxLayout(content)
        main.setContentsMargins(26, 22, 26, 22)
        main.setSpacing(16)

        top = QFrame()
        top.setObjectName("topbar")
        top_row = QHBoxLayout(top)
        top_row.setContentsMargins(18, 12, 18, 12)
        top_titles = QVBoxLayout()
        eyebrow = QLabel("VOICE WORKSPACE")
        eyebrow.setObjectName("eyebrow")
        top_titles.addWidget(eyebrow)
        top_titles.addWidget(QLabel("Панель управления голосом"))
        top_row.addLayout(top_titles)
        top_row.addStretch()
        self.status = QLabel("●  AI ENGINE: NOT CONNECTED")
        self.status.setStyleSheet("color:#e5b96d;font-weight:800")
        top_row.addWidget(self.status)
        main.addWidget(top)

        self.pages = QStackedWidget()
        self.pages.addWidget(self.studio_page())
        self.pages.addWidget(self.devices_page())
        self.pages.addWidget(self.about_page())
        main.addWidget(self.pages, 1)
        row.addWidget(content, 1)
        self.setCentralWidget(root)
        self.refresh_devices()

    def navigate(self, index: int):
        self.pages.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)

    def studio_page(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.setContentsMargins(0, 2, 0, 0)
        box.setSpacing(15)

        hero = QFrame()
        hero.setObjectName("hero")
        hero_row = QHBoxLayout(hero)
        hero_row.setContentsMargins(24, 22, 24, 22)
        copy = QVBoxLayout()
        eyebrow = QLabel("REAL-TIME VOICE TRANSFORMATION")
        eyebrow.setObjectName("eyebrow")
        copy.addWidget(eyebrow)
        headline = QLabel("Твой голос. Новый характер.")
        headline.setStyleSheet("font-size:23pt;font-weight:850")
        copy.addWidget(headline)
        desc = QLabel("Выбери голосовую модель, настрой звук и используй изменённый голос в любимых приложениях.")
        desc.setObjectName("muted")
        desc.setWordWrap(True)
        copy.addWidget(desc)
        hero_row.addLayout(copy, 1)
        emblem = QLabel("M")
        emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        emblem.setFixedSize(108, 108)
        emblem.setStyleSheet("font-size:58pt;font-weight:900;color:#b5a2ff;background:#292044;border-radius:22px")
        hero_row.addWidget(emblem)
        box.addWidget(hero)

        metrics = QGridLayout()
        metrics.setSpacing(12)
        for col, (value, label) in enumerate((("RVC", "AI ENGINE"), ("—", "LATENCY"), ("6 GB", "TARGET VRAM"))):
            tile, tile_box = make_card(value, label)
            tile_box.itemAt(0).widget().setObjectName("metric")
            metrics.addWidget(tile, 0, col)
        box.addLayout(metrics)

        model, model_box = make_card("Голосовая модель", "Локальные RVC-модели будут отображаться здесь после подключения AI-движка.")
        self.model_combo = QComboBox()
        self.model_combo.addItem("Модели пока не добавлены")
        self.model_combo.setEnabled(False)
        model_box.addWidget(self.model_combo)
        box.addWidget(model)

        controls = QHBoxLayout()
        self.start_button = QPushButton("▶   ЗАПУСТИТЬ ПРЕОБРАЗОВАНИЕ")
        self.start_button.setObjectName("primary")
        self.start_button.setEnabled(False)
        self.start_button.setToolTip("Сначала необходимо подключить RVC inference engine.")
        controls.addWidget(self.start_button, 2)
        self.stop_button = QPushButton("■   ОСТАНОВИТЬ")
        self.stop_button.setEnabled(False)
        controls.addWidget(self.stop_button, 1)
        box.addLayout(controls)

        notice = QLabel("ПРЕДВАРИТЕЛЬНАЯ СБОРКА  ·  НЕЙРОСЕТЕВОЕ ПРЕОБРАЗОВАНИЕ ЕЩЁ НЕ ПОДКЛЮЧЕНО")
        notice.setObjectName("muted")
        notice.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box.addWidget(notice)
        box.addStretch()
        return page

    def devices_page(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.setContentsMargins(0, 2, 0, 0)
        title = QLabel("Аудиоустройства")
        title.setObjectName("section")
        box.addWidget(title)
        intro = QLabel("Выбери микрофон и выход. Для Discord и игр позже настроим виртуальный аудиокабель.")
        intro.setObjectName("muted")
        intro.setWordWrap(True)
        box.addWidget(intro)

        input_card, input_box = make_card("ВХОД  ·  МИКРОФОН")
        self.input_combo = QComboBox()
        input_box.addWidget(self.input_combo)
        box.addWidget(input_card)

        output_card, output_box = make_card("ВЫХОД  ·  НАУШНИКИ / VIRTUAL CABLE")
        self.output_combo = QComboBox()
        output_box.addWidget(self.output_combo)
        box.addWidget(output_card)

        device_actions = QHBoxLayout()
        refresh = QPushButton("↻   ОБНОВИТЬ СПИСОК")
        refresh.clicked.connect(self.refresh_devices)
        device_actions.addWidget(refresh)
        self.test_devices_button = QPushButton("✓   ПРОВЕРИТЬ УСТРОЙСТВА")
        self.test_devices_button.clicked.connect(self.test_audio_devices)
        device_actions.addWidget(self.test_devices_button)
        box.addLayout(device_actions)
        self.device_info = QLabel("Список устройств не проверен.")
        self.device_info.setObjectName("muted")
        box.addWidget(self.device_info)
        box.addStretch()
        return page

    def about_page(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.setContentsMargins(0, 2, 0, 0)
        panel, panel_box = make_card("MILA VOICE AI", "Настольная программа для преобразования голоса в реальном времени.")
        for line in (
            "Версия интерфейса: 0.2.0",
            "Платформа: Windows 10 / 11, 64-bit",
            "Целевая видеокарта: NVIDIA GTX 1660 Super 6 GB",
            "Технология: RVC — подключение следующим этапом",
            "Статус: предварительная сборка",
        ):
            item = QLabel("•  " + line)
            item.setWordWrap(True)
            panel_box.addWidget(item)
        box.addWidget(panel)
        box.addStretch()
        return page

    def test_audio_devices(self):
        input_id = self.input_combo.currentData()
        output_id = self.output_combo.currentData()
        if input_id is None or output_id is None:
            QMessageBox.warning(self, "Проверка аудио", "Сначала выбери доступный микрофон и устройство вывода.")
            return

        results = []
        try:
            device = sd.query_devices(int(input_id))
            rate = int(device["default_samplerate"])
            sd.check_input_settings(device=int(input_id), channels=1, samplerate=rate, dtype="float32")
            results.append(f"✓ Микрофон: {device['name']}\n  Поддерживается вход, 1 канал, {rate} Гц.")
        except Exception as exc:
            results.append(f"✕ Ошибка микрофона: {exc}")

        try:
            device = sd.query_devices(int(output_id))
            rate = int(device["default_samplerate"])
            channels = min(2, int(device["max_output_channels"]))
            sd.check_output_settings(device=int(output_id), channels=channels, samplerate=rate, dtype="float32")
            results.append(f"✓ Вывод: {device['name']}\n  Поддерживается выход, {channels} канал(а), {rate} Гц.")
        except Exception as exc:
            results.append(f"✕ Ошибка устройства вывода: {exc}")

        QMessageBox.information(self, "Результат проверки аудио", "\n\n".join(results))

    def refresh_devices(self):
        try:
            devices = sd.query_devices()
            inputs = [(str(d["name"]), i) for i, d in enumerate(devices) if int(d["max_input_channels"]) > 0]
            outputs = [(str(d["name"]), i) for i, d in enumerate(devices) if int(d["max_output_channels"]) > 0]
            self.input_combo.clear()
            self.output_combo.clear()
            for name, index in inputs:
                self.input_combo.addItem(name, index)
            for name, index in outputs:
                self.output_combo.addItem(name, index)
            if not inputs:
                self.input_combo.addItem("Микрофоны не найдены")
            if not outputs:
                self.output_combo.addItem("Выходы не найдены")
            self.device_info.setText(f"Найдено устройств: входов — {len(inputs)}, выходов — {len(outputs)}.")
        except Exception as exc:
            self.input_combo.clear()
            self.output_combo.clear()
            self.input_combo.addItem("Список недоступен")
            self.output_combo.addItem("Список недоступен")
            self.device_info.setText(f"Ошибка аудиоподсистемы: {exc}")
