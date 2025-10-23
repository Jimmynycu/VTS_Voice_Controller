from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QPushButton, QLabel,
    QTextEdit, QComboBox, QGroupBox, QFormLayout
)
from PyQt6.QtGui import QIcon
from typing import Dict, Any

class MainWindow(QMainWindow):
    def __init__(self, translations: Dict[str, Any], parent: QWidget = None):
        super().__init__(parent)
        self.translations = translations
        self.current_lang_code = "en"  # Default language
        self._init_ui()

    def _init_ui(self):
        # Main window setup
        self.setWindowTitle("VTS Voice Controller")
        self.setGeometry(100, 100, 600, 500)
        self.setWindowIcon(QIcon("icon.png"))  # Optional: Add an icon

        # Central widget and layout
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # --- Status Display ---
        status_group = QGroupBox()
        status_layout = QFormLayout(status_group)
        self.status_app_label = QLabel("Idle")
        self.status_vts_label = QLabel("Disconnected")
        self.status_asr_label = QLabel("Idle")
        status_layout.addRow("Application:", self.status_app_label)
        status_layout.addRow("VTube Studio:", self.status_vts_label)
        status_layout.addRow("ASR:", self.status_asr_label)
        main_layout.addWidget(status_group)

        # --- Controls ---
        controls_group = QGroupBox()
        controls_layout = QFormLayout(controls_group)
        self.start_button = QPushButton()
        self.stop_button = QPushButton()
        self.stop_button.setEnabled(False)
        self.language_selector = QComboBox()
        self.mode_selector = QComboBox()
        self.mode_selector.addItems(["fast", "accurate", "emotion"])

        # Populate language selector
        if self.translations:
            for lang_code, lang_data in self.translations.items():
                self.language_selector.addItem(lang_data.get("language_name", lang_code), lang_code)

        controls_layout.addRow(self.start_button, self.stop_button)
        controls_layout.addRow("Language:", self.language_selector)
        controls_layout.addRow("Recognition Mode:", self.mode_selector)
        main_layout.addWidget(controls_group)

        # --- Log Display ---
        log_group = QGroupBox()
        log_layout = QVBoxLayout(log_group)
        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        log_layout.addWidget(self.log_display)
        main_layout.addWidget(log_group)

        # Apply initial translations
        self.retranslate_ui(self.current_lang_code)

    def retranslate_ui(self, lang_code: str):
        self.current_lang_code = lang_code
        lang_map = self.translations.get(lang_code, {})

        self.setWindowTitle(lang_map.get("window_title", "VTS Voice Controller"))
        self.findChildren(QGroupBox)[0].setTitle(lang_map.get("status_group_title", "Status"))
        self.findChildren(QGroupBox)[1].setTitle(lang_map.get("controls_group_title", "Controls"))
        self.findChildren(QGroupBox)[2].setTitle(lang_map.get("log_group_title", "Log"))

        self.start_button.setText(lang_map.get("start_button", "Start"))
        self.stop_button.setText(lang_map.get("stop_button", "Stop"))

    def set_status(self, app: str = None, vts: str = None, asr: str = None):
        if app is not None:
            self.status_app_label.setText(app)
        if vts is not None:
            self.status_vts_label.setText(vts)
        if asr is not None:
            self.status_asr_label.setText(asr)

    def set_controls_enabled(self, enabled: bool):
        """Enable or disable interactive controls."""
        self.start_button.setEnabled(enabled)
        self.stop_button.setEnabled(not enabled)
        self.language_selector.setEnabled(enabled)
        self.mode_selector.setEnabled(enabled)

    def append_log(self, message: str):
        self.log_display.append(message)
        self.log_display.verticalScrollBar().setValue(self.log_display.verticalScrollBar().maximum())