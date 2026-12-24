from __future__ import annotations

import sounddevice as sd
from pathlib import Path
from mila_voice.voice_fx import PRESETS, VoiceStream
import sys
import json
import math
import random
import time
import shutil
from PySide6.QtCore import QStandardPaths, QSettings, QRectF, QProcess, QTimer, QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QLinearGradient, QRadialGradient, QPen, QBrush
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QLineEdit
from PySide6.QtWidgets import QFileDialog
from PySide6.QtWidgets import (
    QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QMainWindow, QDialog, QTextBrowser, QScrollArea, QProgressBar,
    QPushButton, QStackedWidget, QVBoxLayout, QWidget, QMessageBox
)

STYLE = """
QMainWindow,QWidget{background:transparent;color:#eef0ff;font-family:"Segoe UI";font-size:10pt}
QWidget#centralRoot{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #1b2040,stop:0.32 #0b1020,stop:0.72 #111025,stop:1 #24183b)}
QFrame#sidebar{background:rgba(20,24,44,225);border-right:1px solid rgba(194,178,255,95)}
QFrame#topbar,QFrame#card{background:rgba(48,52,83,145);border:1px solid rgba(207,195,255,105);border-top:1px solid rgba(255,255,255,125);border-radius:22px}
QFrame#hero{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 rgba(134,102,220,220),stop:0.48 rgba(68,62,126,205),stop:1 rgba(35,59,101,220));border:1px solid rgba(225,213,255,180);border-radius:28px}
QLabel#brand{font-size:27pt;font-weight:900;color:#faf8ff}
QLabel#eyebrow{color:#c2b1ff;font-size:8pt;font-weight:800;letter-spacing:2px}
QLabel#muted{color:#a5adc4}
QLabel#section{font-size:15pt;font-weight:750;color:#f5f2ff}
QLabel#metric{font-size:25pt;font-weight:900;color:#ffffff}
QPushButton{background:rgba(116,119,164,85);border:1px solid rgba(212,204,255,110);border-radius:14px;padding:13px 17px;font-weight:700;color:#f5f2ff}
QPushButton:hover{background:rgba(128,101,232,125);border-color:#b9a7ff}
QPushButton:pressed{background:rgba(105,79,207,180)}
QPushButton:disabled{color:#71798f;background:rgba(35,39,56,130);border-color:rgba(130,137,165,25)}
QPushButton#primary{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #8065e8,stop:1 #9b75f0);border:1px solid #c1aaff;color:white;padding:15px}
QPushButton:checked { background: rgba(137,113,235,180); border: 1px solid #c9b9ff; color: white; }
QPushButton#primary:hover{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #947cf4,stop:1 #b08afa)}
QPushButton#nav{text-align:left;padding:14px;background:transparent;border:1px solid transparent;color:#b5bdd2}
QPushButton#nav:checked{background:rgba(129,100,226,65);color:#f0eaff;border:1px solid rgba(185,163,255,105)}
QComboBox{background:rgba(12,17,35,220);border:1px solid rgba(204,190,255,120);border-radius:14px;padding:14px;min-height:22px;color:#ffffff}
QComboBox:hover{border-color:#a58cff}
QComboBox QAbstractItemView{background:#171a2a;color:#f4f1ff;selection-background-color:#604bb2;border:1px solid #62548e}
"""

GLASS_STYLE = """
QWidget#centralRoot { background: transparent; }
QFrame#sidebar { background: rgba(22, 26, 49, 210); border-right: 1px solid rgba(207, 209, 255, 85); }
QFrame#topbar, QFrame#card {
    background: qlineargradient(x1:0,y1:0,x2:0.7,y2:1,
        stop:0 rgba(116,127,170,135), stop:0.16 rgba(65,72,108,155),
        stop:0.65 rgba(39,46,76,170), stop:1 rgba(76,79,115,150));
    border: 1px solid rgba(203,211,255,95);
    border-top: 1px solid rgba(245,246,255,160);
    border-radius: 24px;
}
QFrame#hero {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 rgba(111,71,172,205), stop:0.3 rgba(68,43,110,195),
        stop:0.65 rgba(35,23,61,190), stop:1 rgba(52,31,82,200));
    border: 1px solid rgba(232,221,255,175);
    border-top: 2px solid rgba(255,255,255,190);
    border-radius: 30px;
}
QPushButton { border-radius: 17px; }
QPushButton#nav:checked { background: rgba(155,140,246,90); border: 1px solid rgba(216,206,255,130); }
QLineEdit, QListWidget {
    background: rgba(15,20,42,175);
    border: 1px solid rgba(198,202,255,95);
    border-radius: 16px;
    padding: 8px;
    color: #f5f2ff;
    selection-background-color: #6654ad;
}
QListWidget::item { padding: 10px; border-radius: 10px; }
QListWidget::item:selected { background: rgba(143,119,231,150); }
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


class GlassWorkspace(QWidget):
    """Animated black and violet sky behind the studio panels."""
    def __init__(self):
        super().__init__()
        rng = random.Random(42)
        self.stars = [(rng.random(), rng.random(), rng.uniform(0.45, 1.55),
                       rng.uniform(0, math.tau)) for _ in range(180)]
        self.started = time.monotonic()
        self.comet_at = 12.0
        self.rng = random.Random()
        self.timer = QTimer(self)
        self.timer.setInterval(40)
        self.timer.timeout.connect(self.update)
        self.timer.start()

    def showEvent(self, event):
        super().showEvent(event)
        self.timer.start()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect())
        width, height = rect.width(), rect.height()
        base = QLinearGradient(rect.topLeft(), rect.bottomRight())
        base.setColorAt(0, QColor("#08070d"))
        base.setColorAt(0.52, QColor("#100b1c"))
        base.setColorAt(1, QColor("#1b102b"))
        painter.fillRect(rect, base)
        for x, y, radius, color in (
            (0.32, 0.08, 0.52, "#502b96"),
            (0.95, 0.42, 0.40, "#422078"),
            (0.53, 0.98, 0.48, "#562e83"),
        ):
            glow = QRadialGradient(width * x, height * y, width * radius)
            tint = QColor(color)
            tint.setAlpha(110)
            glow.setColorAt(0, tint)
            tint.setAlpha(0)
            glow.setColorAt(1, tint)
            painter.fillRect(rect, glow)
        elapsed = time.monotonic() - self.started
        for x, y, radius, phase in self.stars:
            alpha = int(130 + 75 * math.sin(elapsed * 0.65 + phase))
            color = QColor("#d7c5ff" if radius > 1 else "#a99cce")
            color.setAlpha(alpha)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawEllipse(QPointF(x * width, y * height), radius, radius)
        progress = (elapsed - self.comet_at) / 2.4
        if 0 <= progress < 1:
            head = QPointF(width * (1.10 - 1.25 * progress),
                           height * (0.04 + 0.62 * progress))
            fade = math.sin(math.pi * progress)
            end = QPointF(head.x() + width * 0.17, head.y() - height * 0.084)
            trail = QLinearGradient(head, end)
            trail.setColorAt(0, QColor(231, 213, 255, int(240 * fade)))
            trail.setColorAt(0.25, QColor(160, 100, 255, int(160 * fade)))
            trail.setColorAt(1, QColor(100, 48, 220, 0))
            for thickness in (8, 3, 1):
                pen = QPen(QBrush(trail), thickness)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                painter.setPen(pen)
                painter.drawLine(head, end)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(245, 230, 255, int(255 * fade)))
            painter.drawEllipse(head, 3, 3)
        elif progress >= 1:
            self.comet_at = elapsed + self.rng.uniform(30, 65)
        painter.end()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("MILA VOICE AI")
        self.resize(1280, 820)
        self.setMinimumSize(760, 540)
        self.setStyleSheet(STYLE + GLASS_STYLE)

        root = GlassWorkspace()
        root.setObjectName("centralRoot")
        row = QHBoxLayout(root)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(180)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(20, 30, 20, 24)
        logo = QLabel("MILA")
        logo.setObjectName("brand")
        side.addWidget(logo)
        tagline = QLabel("VOICE  /  AI STUDIO")
        tagline.setObjectName("eyebrow")
        side.addWidget(tagline)
        side.addSpacing(36)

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
        foot = QLabel("BUILD 0.4.0  •  WINDOWS")
        foot.setObjectName("muted")
        side.addWidget(foot)
        row.addWidget(sidebar)

        content = QWidget()
        main = QVBoxLayout(content)
        main.setContentsMargins(20, 20, 20, 20)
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
        self.status = QLabel("●  RVC: ОЖИДАНИЕ")
        self.status.setStyleSheet("color:#e5b96d;font-weight:800")
        top_row.addWidget(self.status)
        main.addWidget(top)

        self.pages = QStackedWidget()
        self.pages.addWidget(self.studio_page())
        self.pages.addWidget(self.devices_page())
        self.pages.addWidget(self.about_page())
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self.pages)
        scroll.viewport().setAutoFillBackground(False)
        main.addWidget(scroll, 1)
        row.addWidget(content, 1)
        self.setCentralWidget(root)
        self.refresh_devices()
        self.refresh_models()
        self.settings = QSettings("MILA", "MILA VOICE AI")
        self.restore_preferences()
        self.engine_process = None
        self.engine_log = ""
        self.voice_stream = VoiceStream()
        self.monitor_stream = VoiceStream()
        preset = self.settings.value("studio/preset", 0, type=int)
        if not self.settings.contains("studio/presetVersion") and preset == 6:
            preset = len(PRESETS)
        self.settings.setValue("studio/presetVersion", 2)
        self.select_preset(preset)
        self.audio_timer = QTimer(self)
        self.audio_timer.setInterval(500)
        self.audio_timer.timeout.connect(self.check_audio_health)
        self.audio_timer.start()
        self.input_combo.currentIndexChanged.connect(self.device_selection_changed)
        self.output_combo.currentIndexChanged.connect(self.device_selection_changed)
        self.monitor_output.currentIndexChanged.connect(self.device_selection_changed)
        if not self.settings.value("guide/seen", False, type=bool):
            QTimer.singleShot(0, self.show_guide)

    def restore_preferences(self):
        model = self.settings.value("studio/model", "", type=str)
        index = self.model_combo.findData(model)
        if index >= 0:
            self.model_combo.setCurrentIndex(index)
            self.sync_voice_list()
        monitor = self.settings.value("audio/monitor", "", type=str)
        index = self.monitor_output.findText(monitor)
        if index >= 0:
            self.monitor_output.setCurrentIndex(index)
        for key, combo in (("input", self.input_combo), ("output", self.output_combo)):
            name = self.settings.value("audio/" + key, "", type=str)
            index = combo.findText(name)
            if index >= 0:
                combo.setCurrentIndex(index)

    def closeEvent(self, event):
        self.settings.setValue("audio/monitor", self.monitor_output.currentText())
        self.settings.setValue("studio/preset", self.preset_index)
        self.settings.setValue("studio/model", self.model_combo.currentData() or "")
        for key, combo in (("input", self.input_combo), ("output", self.output_combo)):
            if combo.currentData() is not None:
                self.settings.setValue("audio/" + key, combo.currentText())
        self.settings.sync()
        self.stop_monitor()
        self.stop_conversion()
        if self.engine_process and self.engine_process.state() != QProcess.ProcessState.NotRunning:
            self.engine_process.kill()
            self.engine_process.waitForFinished(2000)
        super().closeEvent(event)

    def navigate(self, index: int):
        self.pages.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)

    def studio_page(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.setContentsMargins(0, 2, 0, 0)
        box.setSpacing(20)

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
        emblem.setStyleSheet("font-size:58pt;font-weight:900;color:#d0b5ff;background:#241333;border-radius:22px")
        hero_row.addWidget(emblem)
        box.addWidget(hero)

        voices, voices_box = make_card("Выбери голос", "Встроенные эффекты работают без загрузки моделей.")
        grid = QGridLayout()
        grid.setSpacing(8)
        self.preset_buttons = []
        for i, (name, _) in enumerate(PRESETS + (("RVC · нейросеть", None),)):
            button = QPushButton(name)
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, index=i: self.select_preset(index))
            grid.addWidget(button, i // 3, i % 3)
            self.preset_buttons.append(button)
        voices_box.addLayout(grid)
        box.addWidget(voices)

        self.model_panel, model_box = make_card("Голосовая модель", "Выбери голос из локальной библиотеки или добавь файл модели.")
        self.model_combo = QComboBox()
        self.model_combo.hide()
        self.voice_search = QLineEdit()
        self.voice_search.setPlaceholderText("Поиск по имени голоса…")
        model_box.addWidget(self.voice_search)
        self.voice_list = QListWidget()
        self.voice_list.setMinimumHeight(88)
        self.voice_list.setMaximumHeight(150)
        model_box.addWidget(self.voice_list)
        self.voice_search.textChanged.connect(self.filter_voices)
        self.voice_list.currentItemChanged.connect(self.select_voice)
        model_actions = QHBoxLayout()
        import_model = QPushButton("＋  ДОБАВИТЬ RVC-МОДЕЛЬ (.PTH)")
        import_model.clicked.connect(self.import_model)
        model_actions.addWidget(import_model)
        refresh_models = QPushButton("↻  ОБНОВИТЬ")
        refresh_models.clicked.connect(self.refresh_models)
        model_actions.addWidget(refresh_models)
        model_box.addLayout(model_actions)
        self.model_hint = QLabel("Выбери модель и аудиоустройства перед запуском.")
        self.model_hint.setObjectName("muted")
        self.model_hint.setWordWrap(True)
        model_box.addWidget(self.model_hint)
        box.addWidget(self.model_panel)

        self.monitor_button = QPushButton("🎧   Проверить голос")
        self.monitor_button.setCheckable(True)
        self.monitor_button.setToolTip("Включает прослушивание микрофона в наушниках.")
        self.monitor_button.clicked.connect(self.toggle_monitor)
        box.addWidget(self.monitor_button)
        self.level_meter = QProgressBar()
        self.level_meter.setRange(0, 100)
        self.level_meter.setValue(0)
        self.level_meter.setFormat("Уровень микрофона · %p%")
        box.addWidget(self.level_meter)

        controls = QHBoxLayout()
        self.start_button = QPushButton("▶   ЗАПУСТИТЬ ПРЕОБРАЗОВАНИЕ")
        self.start_button.setObjectName("primary")
        self.start_button.clicked.connect(self.start_conversion)
        controls.addWidget(self.start_button, 2)
        self.stop_button = QPushButton("■   ОСТАНОВИТЬ")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_conversion)
        controls.addWidget(self.stop_button, 1)
        box.addLayout(controls)

        self.engine_button = QPushButton("Настроить Python для RVC")
        self.engine_button.clicked.connect(self.configure_engine)
        box.addWidget(self.engine_button)
        notice = QLabel("MILA  ·  ГОЛОСОВАЯ СТУДИЯ")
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
        self.monitor_output = QComboBox()
        monitor_card, monitor_box = make_card("Выход проверки", "Выбери наушники для прослушивания своего голоса.")
        monitor_box.addWidget(self.monitor_output)
        box.addWidget(monitor_card)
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
            "Версия интерфейса: 0.4.0",
            "Платформа: Windows 10 / 11, 64-bit",
            "Целевая видеокарта: NVIDIA GTX 1660 Super 6 GB",
            "Технология: RVC · отдельное окружение",
            "Статус: экспериментальный потоковый режим",
        ):
            item = QLabel("•  " + line)
            item.setWordWrap(True)
            panel_box.addWidget(item)
        box.addWidget(panel)
        guide = QPushButton("Открыть приветствие и инструкцию")
        guide.clicked.connect(self.show_guide)
        box.addWidget(guide)
        box.addStretch()
        return page

    def show_guide(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Добро пожаловать в MILA")
        dialog.resize(610, 580)
        layout = QVBoxLayout(dialog)
        title = QLabel("MILA  /  Добро пожаловать")
        title.setObjectName("section")
        layout.addWidget(title)
        guide = QTextBrowser()
        guide.setStyleSheet("background:#171020; color:#eee6ff; border:1px solid #513775; border-radius:14px; padding:12px;")
        guide.setOpenExternalLinks(True)
        guide.setHtml("""
        <h2>Голосовая студия MILA</h2>
        <p>Меняй звучание микрофона в реальном времени. Выбери встроенный эффект
        или подключи нейросетевую модель RVC.</p>
        <h3>Быстрый старт</h3>
        <ol>
        <li>В разделе «Аудиоустройства» выбери микрофон и выход.</li>
        <li>В «Выход проверки» выбери наушники. Нажми «Проверить голос»,
        чтобы услышать встроенный эффект. Повторное нажатие выключает прослушивание.
        Для RVC проверка воспроизводит исходный микрофон.</li>
        <li>Выбери эффект в студии и запусти преобразование.</li>
        </ol>
        <h3>Как получить более естественный женский голос</h3>
        <p>Встроенный пресет меняет высоту и окраску звука. Для изменения тембра
        выбери RVC v2 с поддержкой высоты тона (f0). Используй модель, которую
        создал сам или получил с разрешением владельца голоса.</p>
        <ol>
        <li>Установи 64-битный Python 3.10 и драйвер NVIDIA при использовании CUDA.</li>
        <li>Запусти scripts/setup_engine.bat из папки MILA. Первичная установка
        и загрузка базовых файлов потребуют интернета и нескольких ГБ места.</li>
        <li>Получи у автора разрешённую к использованию модель RVC v2 с f0
        в формате .pth или обучи свою по документации RVC. Базовый кодировщик
        сам по себе не является голосом.</li>
        <li>В студии выбери «RVC · нейросеть» и добавь файл .pth через кнопку импорта.</li>
        <li>Выбери модель и запусти преобразование. Базовый кодировщик
        загружается при первом запуске RVC.</li>
        </ol>
        <p><a href="https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI">Документация RVC</a></p>
        <h3>Куда идёт звук</h3>
        <p>Проверка голоса использует «Выход проверки». Для преобразования
        используется выход на странице аудиоустройств. Если там выбраны наушники,
        ты будешь слышать преобразованный голос во время работы студии.
        Для передачи в другие приложения выбери виртуальный кабель.</p>
        <h3>Для Discord и игр</h3>
        <p>Установи виртуальный аудиокабель. В MILA выбери его выход,
        а в другом приложении — соответствующий вход. Наушники используй для проверки,
        чтобы избежать эха. Программа не включает прослушивание автоматически.</p>
        """)
        layout.addWidget(guide)
        next_button = QPushButton("Далее  →  В студию")
        next_button.setObjectName("primary")
        next_button.clicked.connect(dialog.accept)
        layout.addWidget(next_button)
        dialog.exec()
        self.settings.setValue("guide/seen", True)

    def device_selection_changed(self, *args):
        if self.monitor_stream.stream is not None:
            self.stop_monitor()
        if self.voice_stream.stream is not None or (
            self.engine_process and self.engine_process.state() != QProcess.ProcessState.NotRunning
        ):
            self.stop_conversion()

    def check_audio_health(self):
        monitor_error = self.monitor_stream.running_error()
        conversion_error = self.voice_stream.running_error()
        if monitor_error:
            self.stop_monitor()
            self.status.setText("●  ОШИБКА ПРОВЕРКИ")
            QMessageBox.warning(self, "Проверка микрофона", monitor_error)
        elif conversion_error:
            self.stop_conversion()
            self.status.setText("●  ОШИБКА АУДИО")
            QMessageBox.warning(self, "Преобразование", conversion_error)
        level = getattr(self.monitor_stream, "level", 0.0) if self.monitor_stream.stream else 0.0
        self.level_meter.setValue(min(100, max(0, int(level * 300))))

    def stop_monitor(self):
        self.monitor_stream.stop()
        if hasattr(self, "level_meter"):
            self.level_meter.setValue(0)
        self.monitor_button.setChecked(False)
        self.monitor_button.setText("🎧   Проверить голос")
        if hasattr(self, "status") and self.monitor_stream.stream is None:
            self.status.setText("●  ГОЛОС: ОЖИДАНИЕ")

    def toggle_monitor(self, checked):
        if not checked:
            self.stop_monitor()
            return
        input_id = self.input_combo.currentData()
        output_id = self.monitor_output.currentData()
        if input_id is None or output_id is None:
            self.stop_monitor()
            QMessageBox.warning(self, "Проверка", "Выбери микрофон и наушники в аудиоустройствах.")
            return
        self.stop_conversion()
        try:
            pitch = PRESETS[self.preset_index][1] if self.preset_index < len(PRESETS) else 0
            self.monitor_stream.set_pitch(pitch)
            self.monitor_stream.start(int(input_id), int(output_id))
        except Exception as exc:
            self.stop_monitor()
            QMessageBox.warning(self, "Проверка", str(exc))
            return
        self.monitor_button.setText("■   Выключить проверку")
        self.status.setText("●  ПРОВЕРКА МИКРОФОНА")

    def start_builtin(self):
        input_id = self.input_combo.currentData()
        output_id = self.output_combo.currentData()
        if input_id is None or output_id is None:
            QMessageBox.warning(self, "Аудио", "Выбери микрофон и выход в разделе аудиоустройств.")
            return
        try:
            self.voice_stream.set_pitch(PRESETS[self.preset_index][1])
            self.voice_stream.start(int(input_id), int(output_id))
        except Exception as exc:
            QMessageBox.warning(self, "Аудио", str(exc))
            return
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.status.setText("●  ГОЛОС: АКТИВЕН")

    def select_preset(self, index):
        if not 0 <= index <= len(PRESETS):
            index = 0
        previous = getattr(self, "preset_index", index)
        if (previous == len(PRESETS)) != (index == len(PRESETS)):
            self.stop_monitor()
            self.stop_conversion()
        self.preset_index = index
        for i, button in enumerate(self.preset_buttons):
            button.setChecked(i == index)
        neural = index == len(PRESETS)
        self.model_panel.setVisible(neural)
        self.engine_button.setVisible(neural)
        if not neural:
            self.voice_stream.set_pitch(PRESETS[index][1])
            self.monitor_stream.set_pitch(PRESETS[index][1])
        self.settings.setValue("studio/preset", index)

    def configure_engine(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Выбери python.exe из окружения .engine", "", "Python (python.exe);;Все файлы (*.*)"
        )
        if path:
            self.settings.setValue("engine/python", path)
            self.settings.sync()
            QMessageBox.information(self, "RVC", "Путь сохранён.")

    def start_conversion(self):
        self.stop_monitor()
        if self.preset_index < len(PRESETS):
            self.start_builtin()
            return
        if self.engine_process and self.engine_process.state() != QProcess.ProcessState.NotRunning:
            return
        model = self.model_combo.currentData()
        input_id = self.input_combo.currentData()
        output_id = self.output_combo.currentData()
        if not model or input_id is None or output_id is None:
            QMessageBox.warning(self, "Запуск RVC", "Выбери голос, микрофон и выход.")
            return
        root = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[2]
        default_python = root / ".engine" / "Scripts" / "python.exe"
        python = self.settings.value("engine/python", str(default_python), type=str)
        if not Path(python).is_file():
            QMessageBox.information(self, "RVC", "Сначала запусти scripts\\setup_engine.bat или выбери установленный Python для RVC.")
            self.configure_engine()
            return
        worker = Path(__file__).with_name("rvc_worker.py")
        if not worker.is_file():
            QMessageBox.warning(self, "RVC", "Файл обработчика отсутствует.")
            return
        self.engine_log = ""
        self.engine_buffer = ""
        proc = QProcess(self)
        self.engine_process = proc
        proc.readyReadStandardOutput.connect(self.read_engine_output)
        proc.readyReadStandardError.connect(self.read_engine_error)
        proc.finished.connect(self.engine_finished)
        proc.errorOccurred.connect(self.engine_error)
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.status.setText("●  RVC: ЗАГРУЗКА")
        proc.start(python, ["-u", str(worker), "--model", str(model),
                            "--input", str(input_id), "--output", str(output_id)])

    def read_engine_output(self):
        if not self.engine_process:
            return
        self.engine_buffer += bytes(self.engine_process.readAllStandardOutput()).decode("utf-8", "replace")
        while "\n" in self.engine_buffer:
            line, self.engine_buffer = self.engine_buffer.split("\n", 1)
            if not line.startswith("MILA:"):
                continue
            try:
                msg = json.loads(line[5:])
            except ValueError:
                continue
            if msg.get("kind") == "ready":
                self.status.setText("●  RVC: АУДИО ОТКРЫТО")
            elif msg.get("kind") == "error":
                self.engine_log += "\n" + msg.get("message", "")

    def read_engine_error(self):
        if self.engine_process:
            self.engine_log = (self.engine_log + bytes(self.engine_process.readAllStandardError()).decode("utf-8", "replace"))[-6000:]

    def engine_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.engine_log = "Не удалось запустить Python."
            self.engine_finished(1, QProcess.ExitStatus.NormalExit)

    def engine_finished(self, exit_code, exit_status):
        self.read_engine_output()
        self.read_engine_error()
        proc = self.engine_process
        self.engine_process = None
        if proc:
            proc.deleteLater()
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.status.setText("●  RVC: ОЖИДАНИЕ")
        if exit_code != 0 and self.engine_log.strip():
            QMessageBox.warning(self, "RVC остановлен", self.engine_log[-2500:])

    def stop_conversion(self):
        self.voice_stream.stop()
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.status.setText("●  ГОЛОС: ОЖИДАНИЕ")
        if self.engine_process and self.engine_process.state() != QProcess.ProcessState.NotRunning:
            self.engine_process.kill()
            self.stop_button.setEnabled(False)

    def filter_voices(self, text):
        for i in range(self.voice_list.count()):
            item = self.voice_list.item(i)
            item.setHidden(text.casefold() not in item.text().casefold())

    def select_voice(self, current, previous):
        if current is not None:
            index = self.model_combo.findData(current.data(Qt.ItemDataRole.UserRole))
            if index >= 0:
                self.model_combo.setCurrentIndex(index)

    def sync_voice_list(self):
        selected = self.model_combo.currentData()
        self.voice_list.clear()
        for i in range(self.model_combo.count()):
            path = self.model_combo.itemData(i)
            if path is None:
                continue
            item = QListWidgetItem(self.model_combo.itemText(i))
            item.setData(Qt.ItemDataRole.UserRole, path)
            self.voice_list.addItem(item)
            if path == selected:
                self.voice_list.setCurrentItem(item)
        self.filter_voices(self.voice_search.text())

    def model_directory(self) -> Path:
        base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
        folder = Path(base) / "models"
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def refresh_models(self):
        folder = self.model_directory()
        selected = self.model_combo.currentData()
        self.model_combo.clear()
        models = sorted(folder.glob("*.pth"), key=lambda p: p.name.lower())
        for model in models:
            self.model_combo.addItem(model.name, str(model))
        if not models:
            self.model_combo.addItem("RVC-модели пока не добавлены", None)
        if selected:
            index = self.model_combo.findData(selected)
            if index >= 0:
                self.model_combo.setCurrentIndex(index)
        self.sync_voice_list()
        self.model_hint.setText("Библиотека: " + str(len(models)) + " моделей · " + str(folder) + "\nИспользуй только доверенные модели.")

    def import_model(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Добавить RVC-модель", str(Path.home()), "RVC model (*.pth);;Все файлы (*.*)")
        if not files:
            return
        folder = self.model_directory()
        imported, errors = 0, []
        for source in files:
            src = Path(source)
            target = folder / src.name
            try:
                if src.resolve() != target.resolve():
                    if target.exists():
                        target = folder / (src.stem + "_imported" + src.suffix)
                    shutil.copy2(src, target)
                imported += 1
            except OSError as exc:
                errors.append(src.name + ": " + str(exc))
        self.refresh_models()
        message = "Добавлено моделей: " + str(imported) + "."
        if errors:
            message += "\n\nОшибки:\n" + "\n".join(errors)
        QMessageBox.information(self, "Библиотека голосов", message)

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
            if channels < 1:
                raise RuntimeError("Устройство не поддерживает аудиовыход.")
            sd.check_output_settings(device=int(output_id), channels=channels, samplerate=rate, dtype="float32")
            results.append(f"✓ Вывод: {device['name']}\n  Поддерживается выход, {channels} канал(а), {rate} Гц.")
        except Exception as exc:
            results.append(f"✕ Ошибка устройства вывода: {exc}")

        QMessageBox.information(self, "Результат проверки аудио", "\n\n".join(results))

    def refresh_devices(self):
        previous_monitor = self.monitor_output.currentText()
        previous_input = self.input_combo.currentText()
        previous_output = self.output_combo.currentText()
        try:
            devices = sd.query_devices()
            inputs = [(str(d["name"]), i) for i, d in enumerate(devices) if int(d["max_input_channels"]) > 0]
            outputs = [(str(d["name"]), i) for i, d in enumerate(devices) if int(d["max_output_channels"]) > 0]
            self.input_combo.clear()
            self.output_combo.clear()
            self.monitor_output.clear()
            for name, index in inputs:
                self.input_combo.addItem(name, index)
            self.output_combo.addItem("Выбери выход для преобразования", None)
            for name, index in outputs:
                self.output_combo.addItem(name, index)
                self.monitor_output.addItem(name, index)
            for combo, previous in ((self.input_combo, previous_input), (self.output_combo, previous_output)):
                index = combo.findText(previous) if previous else -1
                if index >= 0:
                    combo.setCurrentIndex(index)
            monitor_index = self.monitor_output.findText(previous_monitor) if previous_monitor else -1
            if monitor_index < 0:
                try:
                    monitor_index = self.monitor_output.findData(int(sd.default.device[1]))
                except (ValueError, TypeError):
                    monitor_index = -1
            if monitor_index >= 0:
                self.monitor_output.setCurrentIndex(monitor_index)
            if not inputs:
                self.input_combo.addItem("Микрофоны не найдены")
            if not outputs:
                self.output_combo.addItem("Выходы не найдены")
            self.device_info.setText(f"Найдено устройств: входов — {len(inputs)}, выходов — {len(outputs)}.")
        except Exception as exc:
            self.input_combo.clear()
            self.output_combo.clear()
            self.monitor_output.clear()
            self.input_combo.addItem("Список недоступен")
            self.output_combo.addItem("Список недоступен")
            self.device_info.setText(f"Ошибка аудиоподсистемы: {exc}")

GLASS_STYLE += """
QFrame#sidebar { background: rgba(14, 10, 24, 185); border-right: 1px solid rgba(170, 123, 255, 90); }
QFrame#topbar, QFrame#card {
    background: qlineargradient(x1:0,y1:0,x2:0.8,y2:1,
        stop:0 rgba(65,43,91,165), stop:0.22 rgba(34,24,53,172),
        stop:0.75 rgba(18,14,29,185), stop:1 rgba(49,31,74,170));
    border: 1px solid rgba(169,128,244,95);
    border-top: 1px solid rgba(222,197,255,155);
    border-radius: 24px;
}
QPushButton { background: rgba(57,37,87,155); border: 1px solid rgba(166,123,242,105); }
QPushButton:hover { background: rgba(100,65,154,175); }
QPushButton:checked { background: rgba(122,79,195,195); border: 1px solid #d4baff; }
QPushButton#nav { background: transparent; }
QPushButton#nav:checked { background: rgba(110,69,173,120); }
QPushButton#primary {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #a174ff,stop:0.5 #7544d4,stop:1 #552a9d);
    border: 1px solid #c6a5ff;
}
QLabel#muted { color: #b6a9ca; }
"""

GLASS_STYLE += """
QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }
QProgressBar { background: #1c1329; border: 1px solid #553b77; border-radius: 9px;
               min-height: 22px; color: #eee3ff; text-align: center; }
QProgressBar::chunk { background: #8755df; border-radius: 8px; }
QComboBox { min-width: 90px; padding: 10px; }
QPushButton { padding: 10px 12px; }
"""
