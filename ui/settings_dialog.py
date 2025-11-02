import os
import json
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt

class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setGeometry(200, 200, 500, 300)
        self.config_file = "config.json"
        self.settings = self.load_settings()
        self.init_ui()

    def load_settings(self):
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                return json.load(f)
        return {}

    def save_settings(self):
        with open(self.config_file, 'w') as f:
            json.dump(self.settings, f, indent=4)

    def init_ui(self):
        main_layout = QVBoxLayout()

        # Gemini API Key
        gemini_layout = QHBoxLayout()
        gemini_layout.addWidget(QLabel("Gemini API Key:"))
        self.gemini_api_key_input = QLineEdit(self.settings.get("GEMINI_API_KEY", ""))
        gemini_layout.addWidget(self.gemini_api_key_input)
        main_layout.addLayout(gemini_layout)

        # DashScope API Key (for Qwen3-VL)
        dashscope_layout = QHBoxLayout()
        dashscope_layout.addWidget(QLabel("DashScope API Key (Qwen3-VL):"))
        self.dashscope_api_key_input = QLineEdit(self.settings.get("DASHSCOPE_API_KEY", ""))
        dashscope_layout.addWidget(self.dashscope_api_key_input)
        main_layout.addLayout(dashscope_layout)

        # MiniMax API Key
        minimax_layout = QHBoxLayout()
        minimax_layout.addWidget(QLabel("MiniMax API Key:"))
        self.minimax_api_key_input = QLineEdit(self.settings.get("MINIMAX_API_KEY", ""))
        minimax_layout.addWidget(self.minimax_api_key_input)
        main_layout.addLayout(minimax_layout)

        # MiniMax Group ID
        minimax_group_layout = QHBoxLayout()
        minimax_group_layout.addWidget(QLabel("MiniMax Group ID:"))
        self.minimax_group_id_input = QLineEdit(self.settings.get("MINIMAX_GROUP_ID", ""))
        minimax_group_layout.addWidget(self.minimax_group_id_input)
        main_layout.addLayout(minimax_group_layout)

        # Edge TTS API Key (assuming it needs one, or a specific endpoint)
        edge_tts_layout = QHBoxLayout()
        edge_tts_layout.addWidget(QLabel("Edge TTS Endpoint/Key (if applicable):"))
        self.edge_tts_input = QLineEdit(self.settings.get("EDGE_TTS_KEY", ""))
        edge_tts_layout.addWidget(self.edge_tts_input)
        main_layout.addLayout(edge_tts_layout)

        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Save")
        save_button.clicked.connect(self.accept)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        button_layout.addStretch()
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        main_layout.addLayout(button_layout)

        self.setLayout(main_layout)

    def accept(self):
        self.settings["GEMINI_API_KEY"] = self.gemini_api_key_input.text()
        self.settings["DASHSCOPE_API_KEY"] = self.dashscope_api_key_input.text()
        self.settings["MINIMAX_API_KEY"] = self.minimax_api_key_input.text()
        self.settings["MINIMAX_GROUP_ID"] = self.minimax_group_id_input.text()
        self.settings["EDGE_TTS_KEY"] = self.edge_tts_input.text()
        self.save_settings()
        QMessageBox.information(self, "Settings Saved", "API settings have been saved.")
        super().accept()

    def get_settings(self):
        return self.settings
