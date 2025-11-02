import sys
import os
import json
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QListWidget,
    QListWidgetItem, QLabel, QFileDialog, QSplitter, QFrame,
    QVBoxLayout, QToolBar, QTextEdit, QComboBox, QPushButton,
    QTableWidget, QTableWidgetItem, QAbstractItemView, QHeaderView,
    QMessageBox, QStackedWidget, QScrollArea
)
from PyQt6.QtGui import QIcon, QPixmap, QAction, QKeySequence, QTransform
from PyQt6.QtCore import Qt, QSize, QThread, pyqtSignal

# Import the new logic layer
from core.logic import AppLogic
from ui.settings_dialog import SettingsDialog

class AudioPlayerThread(QThread):
    finished = pyqtSignal()

    def __init__(self, audio_paths, parent=None):
        super().__init__(parent)
        self.audio_paths = audio_paths

    def run(self):
        try:
            from pydub import AudioSegment
            import simpleaudio as sa

            for audio_path in self.audio_paths:
                if os.path.exists(audio_path):
                    audio = AudioSegment.from_file(audio_path)
                    play_obj = sa.play_buffer(
                        audio.raw_data,
                        num_channels=audio.channels,
                        bytes_per_sample=audio.sample_width,
                        sample_rate=audio.frame_rate
                    )
                    play_obj.wait_done()
        except Exception as e:
            # This error occurs in a different thread, so we can't show a QMessageBox directly.
            # For now, we'll just print it.
            print(f"Error in audio playback thread: {e}")
        finally:
            self.finished.emit()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Picture Book TTS Generator")
        self.setGeometry(100, 100, 1400, 800)
        self.current_project_folder = None # Store the current project folder
        self.logic = AppLogic() # Create an instance of the app logic
        self.available_voices = []
        self.init_ui()
        self.update_voice_list() # Initial population of voice list

    def init_ui(self):
        self.create_actions()
        self.create_menus()
        self.create_toolbar()

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left Panel: Page List
        self.page_list_widget = QListWidget()
        self.page_list_widget.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.page_list_widget.setIconSize(QSize(120, 120))
        self.page_list_widget.currentItemChanged.connect(self.on_page_selection_changed)
        
        # Center Panel: Image and Text Editors
        center_panel = QWidget()
        center_layout = QVBoxLayout()
        
        self.image_viewer = QLabel("Import images to start")
        self.image_viewer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_viewer.setFrameShape(QFrame.Shape.StyledPanel)

        self.text_area_stack = QStackedWidget()
        self.narrator_text_edit = QTextEdit("Generated narrator text will appear here.")
        self.narrator_text_edit.textChanged.connect(self.auto_save_narrator_text)
        self.dialogue_view_scroll = QScrollArea()
        self.dialogue_view_scroll.setWidgetResizable(True)
        self.dialogue_view_widget = QWidget()
        self.dialogue_view_layout = QVBoxLayout(self.dialogue_view_widget)
        self.dialogue_view_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.dialogue_view_scroll.setWidget(self.dialogue_view_widget)
        self.text_area_stack.addWidget(self.narrator_text_edit)
        self.text_area_stack.addWidget(self.dialogue_view_scroll)

        center_splitter = QSplitter(Qt.Orientation.Vertical)
        center_splitter.addWidget(self.image_viewer)
        center_splitter.addWidget(self.text_area_stack)
        center_splitter.setSizes([500, 300])

        # Add a rotate button
        self.rotate_button = QPushButton("Rotate Image")
        self.rotate_button.clicked.connect(self.rotate_image)

        center_layout.addWidget(center_splitter)
        center_layout.addWidget(self.rotate_button)
        center_panel.setLayout(center_layout)

        # Right Panel: Config Panel
        config_panel = QFrame()
        config_panel.setFrameShape(QFrame.Shape.StyledPanel)
        config_layout = QVBoxLayout()
        
        # LLM Model Selection
        llm_model_label = QLabel("LLM Model:")
        self.llm_model_switch = QComboBox()
        self.llm_model_switch.addItems(["Gemini", "Qwen3-VL"])
        config_layout.addWidget(llm_model_label)
        config_layout.addWidget(self.llm_model_switch)

        # TTS Model Selection
        tts_model_label = QLabel("TTS Model:")
        self.tts_model_switch = QComboBox()
        self.tts_model_switch.addItems(["MiniMax", "Edge TTS"])
        self.tts_model_switch.currentIndexChanged.connect(self.update_voice_list)
        config_layout.addWidget(tts_model_label)
        config_layout.addWidget(self.tts_model_switch)
        
        mode_label = QLabel("Mode:")
        self.mode_switch = QComboBox()
        self.mode_switch.addItems(["Narrator", "Dialogue"])
        self.mode_switch.currentIndexChanged.connect(self.on_mode_changed)
        
        self.generate_text_button = QPushButton("Generate Text for Page")
        self.generate_text_button.clicked.connect(self.generate_text)
        self.generate_audio_button = QPushButton("Generate Audio for Page")
        self.generate_audio_button.clicked.connect(self.generate_audio)

        char_voice_label = QLabel("Characters & Voices:")
        self.character_voice_table = QTableWidget()
        self.character_voice_table.setColumnCount(2)
        self.character_voice_table.setHorizontalHeaderLabels(["Character", "Voice"])
        self.character_voice_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        config_layout.addWidget(mode_label)
        config_layout.addWidget(self.mode_switch)
        config_layout.addWidget(self.generate_text_button)
        config_layout.addWidget(self.generate_audio_button)
        config_layout.addSpacing(20)
        config_layout.addWidget(char_voice_label)
        config_layout.addWidget(self.character_voice_table)
        config_panel.setLayout(config_layout)

        main_splitter.addWidget(self.page_list_widget)
        main_splitter.addWidget(center_panel)
        main_splitter.addWidget(config_panel)
        main_splitter.setSizes([250, 850, 300])

        self.setCentralWidget(main_splitter)

    def create_actions(self):
        self.import_action = QAction(QIcon.fromTheme("document-open"), "&Import Images...", self)
        self.import_action.triggered.connect(self.import_images)
        self.save_project_action = QAction(QIcon.fromTheme("document-save"), "&Save Project", self)
        self.save_project_action.triggered.connect(self.save_project)
        self.load_project_action = QAction(QIcon.fromTheme("document-open"), "&Load Project...", self)
        self.load_project_action.triggered.connect(self.load_project)
        self.export_audio_action = QAction(QIcon.fromTheme("media-export"), "&Export Audio...", self)
        self.export_audio_action.triggered.connect(self.export_audio)
        self.exit_action = QAction(QIcon.fromTheme("application-exit"), "&Exit", self)
        self.exit_action.triggered.connect(self.close)

        self.settings_action = QAction(QIcon.fromTheme("preferences-system"), "&Settings...", self)
        self.settings_action.triggered.connect(self.open_settings)

    def create_menus(self):
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu("&File")
        file_menu.addAction(self.import_action)
        file_menu.addSeparator()
        file_menu.addAction(self.load_project_action)
        file_menu.addAction(self.save_project_action)
        file_menu.addSeparator()
        file_menu.addAction(self.export_audio_action)
        file_menu.addSeparator()
        file_menu.addAction(self.exit_action)

        edit_menu = menu_bar.addMenu("&Edit")
        edit_menu.addAction(self.settings_action)

    def open_settings(self):
        dialog = SettingsDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            settings = dialog.get_settings()
            self.logic.update_api_keys(settings)
            self.update_voice_list() # Update voices after settings change

    def create_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        self.addToolBar(toolbar)
        toolbar.addAction(self.load_project_action)
        toolbar.addAction(self.save_project_action)
        self.play_audio_button = QPushButton("▶ Play Page Audio")
        self.play_audio_button.clicked.connect(self.play_audio)
        self.stop_audio_button = QPushButton("■ Stop Audio")
        self.stop_audio_button.clicked.connect(self.stop_audio)
        self.stop_audio_button.setEnabled(False)
        toolbar.addSeparator()
        toolbar.addWidget(self.play_audio_button)
        toolbar.addWidget(self.stop_audio_button)

    def on_playback_finished(self):
        self.play_audio_button.setEnabled(True)
        self.stop_audio_button.setEnabled(False)
        self.audio_thread = None

    def play_audio(self):
        current_item = self.page_list_widget.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Warning", "Please select a page with generated audio first.")
            return

        page_id = current_item.data(Qt.ItemDataRole.UserRole)
        current_page_data = next((p for p in self.logic.project_data["pages"] if p["id"] == page_id), None)
        if not current_page_data:
            QMessageBox.critical(self, "Error", "Could not find page data.")
            return

        audio_paths = []
        if current_page_data["mode"] == "Narrator":
            if current_page_data.get("audio_path"):
                audio_paths.append(current_page_data["audio_path"])
        else: # Dialogue Mode
            audio_paths = [d["audio_path"] for d in current_page_data.get("dialogue", []) if d.get("audio_path")]

        if not audio_paths:
            QMessageBox.warning(self, "Warning", "No audio generated for this page yet.")
            return

        self.play_audio_button.setEnabled(False)
        self.stop_audio_button.setEnabled(True)
        self.audio_thread = AudioPlayerThread(audio_paths)
        self.audio_thread.finished.connect(self.on_playback_finished)
        self.audio_thread.start()

    def stop_audio(self):
        if hasattr(self, 'audio_thread') and self.audio_thread and self.audio_thread.isRunning():
            self.audio_thread.terminate() # This is a hard stop, not graceful
            self.audio_thread.wait()
            self.on_playback_finished()

    def on_mode_changed(self, index):
        self.text_area_stack.setCurrentIndex(index)

    def import_images(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Select Images", "", "Image Files (*.png *.jpg *.jpeg)")
        if files:
            for file_path in sorted(files):
                # Add to project_data
                page_id = f"page_{len(self.logic.project_data["pages"]) + 1}"
                self.logic.project_data["pages"].append({
                    "id": page_id,
                    "original_image_path": file_path, # Store original path for copying
                    "image_path": "", # Will be updated on save
                    "mode": "Narrator", # Default mode
                    "text": "",
                    "dialogue": [],
                    "audio_path": "" # Will be updated on audio generation
                })
                # Add to UI list widget
                item = QListWidgetItem()
                item.setText(os.path.basename(file_path))
                item.setData(Qt.ItemDataRole.UserRole, page_id) # Store page_id in UserRole
                item.setIcon(QIcon(file_path))
                self.page_list_widget.addItem(item)
            if self.page_list_widget.count() > 0 and self.page_list_widget.currentRow() == -1:
                self.page_list_widget.setCurrentRow(0)

    def on_page_selection_changed(self, current, prev):
        if current:
            page_id = current.data(Qt.ItemDataRole.UserRole)
            current_page_data = next((p for p in self.logic.project_data["pages"] if p["id"] == page_id), None)
            if current_page_data:
                file_path = current_page_data.get("original_image_path") # Use original_image_path for display
                if file_path and os.path.exists(file_path):
                    pixmap = QPixmap(file_path)
                    scaled_pixmap = pixmap.scaled(self.image_viewer.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    self.image_viewer.setPixmap(scaled_pixmap)
                else:
                    self.image_viewer.setText("Image not found.")
                
                # Update text areas based on mode
                mode = current_page_data.get("mode", "Narrator")
                self.mode_switch.setCurrentText(mode)
                if mode == "Narrator":
                    self.narrator_text_edit.setText(current_page_data.get("text", ""))
                    self.text_area_stack.setCurrentWidget(self.narrator_text_edit)
                    self.update_character_table([], self.logic.project_data.get("character_voices", {}))
                else:
                    self.update_dialogue_view(current_page_data.get("dialogue", []))
                    self.text_area_stack.setCurrentWidget(self.dialogue_view_scroll)
                    all_chars = [d['character'] for d in current_page_data.get("dialogue", [])]
                    unique_chars = list(dict.fromkeys(all_chars))
                    self.update_character_table(unique_chars, self.logic.project_data.get("character_voices", {}))

    def resizeEvent(self, event):
        self.on_page_selection_changed(self.page_list_widget.currentItem(), None)
        super().resizeEvent(event)

    def rotate_image(self):
        current_pixmap = self.image_viewer.pixmap()
        if current_pixmap:
            transform = QTransform().rotate(90)
            rotated_pixmap = current_pixmap.transformed(transform, Qt.TransformationMode.SmoothTransformation)
            self.image_viewer.setPixmap(rotated_pixmap)

    def set_ui_enabled(self, enabled):
        self.generate_text_button.setEnabled(enabled)
        self.generate_audio_button.setEnabled(enabled)
        self.page_list_widget.setEnabled(enabled)
        self.menuBar().setEnabled(enabled)
        self.set_ui_enabled(True)

    def handle_error(self, response):
        error_message = response.get('error', 'Unknown error')
        if "API Key" in error_message or "API key" in error_message:
            reply = QMessageBox.question(self, "API Key Error", 
                                         f"{error_message}\n\nWould you like to open the settings to configure it?",
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, 
                                         QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                self.open_settings()
        else:
            QMessageBox.critical(self, "Error", f"An error occurred: {error_message}")

    def generate_text(self):
        current_item = self.page_list_widget.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Warning", "Please import and select an image first.")
            return

        self.set_ui_enabled(False)
        self.statusBar().showMessage("Generating text from image... Please wait.")

        page_id = current_item.data(Qt.ItemDataRole.UserRole)
        current_page_data = next((p for p in self.logic.project_data["pages"] if p["id"] == page_id), None)
        if not current_page_data:
            QMessageBox.critical(self, "Error", "Could not find page data.")
            self.set_ui_enabled(True)
            return

        image_path = current_page_data["original_image_path"]
        mode = self.mode_switch.currentText()
        llm_model = self.llm_model_switch.currentText()
        response = self.logic.generate_text_for_page(image_path, mode, llm_model)

        self.statusBar().showMessage("Text generation complete.", 5000)
        self.set_ui_enabled(True)

        if response and response["success"]:
            current_page_data["mode"] = mode # Update mode in project data
            if mode == "Narrator":
                current_page_data["text"] = response["text"]
                self.narrator_text_edit.setText(response["text"])
                self.update_character_table([], self.logic.project_data.get("character_voices", {}))
            else: # Dialogue
                current_page_data["dialogue"] = response["dialogue"]
                self.update_dialogue_view(response["dialogue"])
                self.update_character_table(response["characters"], self.logic.project_data.get("character_voices", {}))
        else:
            self.handle_error(response)

    def play_single_audio_file(self, audio_path):
        if audio_path and os.path.exists(audio_path):
            try:
                from pydub import AudioSegment
                import simpleaudio as sa

                audio = AudioSegment.from_file(audio_path)
                play_obj = sa.play_buffer(
                    audio.raw_data,
                    num_channels=audio.channels,
                    bytes_per_sample=audio.sample_width,
                    sample_rate=audio.frame_rate
                )
                # We don't call wait_done() here to allow the UI to remain responsive
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to play audio: {e}")
        else:
            QMessageBox.warning(self, "Warning", "No audio generated for this line yet.")

    def update_dialogue_view(self, dialogue_data):
        for i in reversed(range(self.dialogue_view_layout.count())):
            self.dialogue_view_layout.itemAt(i).widget().setParent(None)
        
        all_chars = [d['character'] for d in dialogue_data]
        unique_chars = list(dict.fromkeys(all_chars))

        for i, item in enumerate(dialogue_data):
            line_widget = QWidget()
            line_layout = QHBoxLayout(line_widget)
            char_combo = QComboBox()
            char_combo.addItems(unique_chars)
            char_combo.setCurrentText(item["character"])
            line_edit = QTextEdit(item["line"])
            line_edit.textChanged.connect(lambda index=i: self.auto_save_dialogue_text(index))
            play_button = QPushButton("▶")
            play_button.setFixedSize(30, 30)

            # Get the audio path for this specific line
            audio_path = item.get("audio_path")
            play_button.clicked.connect(lambda checked=False, path=audio_path: self.play_single_audio_file(path))

            line_layout.addWidget(play_button)
            line_layout.addWidget(char_combo)
            line_layout.addWidget(line_edit)
            self.dialogue_view_layout.addWidget(line_widget)

    def auto_save_narrator_text(self):
        current_item = self.page_list_widget.currentItem()
        if current_item:
            page_id = current_item.data(Qt.ItemDataRole.UserRole)
            current_page_data = next((p for p in self.logic.project_data["pages"] if p["id"] == page_id), None)
            if current_page_data:
                current_page_data["text"] = self.narrator_text_edit.toPlainText()

    def auto_save_dialogue_text(self, index):
        current_item = self.page_list_widget.currentItem()
        if current_item:
            page_id = current_item.data(Qt.ItemDataRole.UserRole)
            current_page_data = next((p for p in self.logic.project_data["pages"] if p["id"] == page_id), None)
            if current_page_data and current_page_data["mode"] == "Dialogue":
                if index < len(current_page_data["dialogue"]):
                    line_widget = self.dialogue_view_layout.itemAt(index).widget()
                    if line_widget:
                        line_edit = line_widget.findChild(QTextEdit)
                        if line_edit:
                            current_page_data["dialogue"][index]["line"] = line_edit.toPlainText()

    def update_character_table(self, characters, voice_map=None):
        if voice_map is None:
            voice_map = {}
        self.character_voice_table.setRowCount(0)
        if "讲述者" not in characters:
            characters.insert(0, "讲述者")
        
        self.character_voice_table.setRowCount(len(characters))
        for i, char_name in enumerate(characters):
            self.character_voice_table.setItem(i, 0, QTableWidgetItem(char_name))
            voice_combo = QComboBox()
            voice_combo.addItems(self.available_voices)
            # Set the saved voice if it exists in the map
            if char_name in voice_map:
                voice_combo.setCurrentText(voice_map[char_name])
            self.character_voice_table.setCellWidget(i, 1, voice_combo)

    def update_voice_list(self):
        tts_model = self.tts_model_switch.currentText()
        response = self.logic.get_available_voices(tts_model)
        if response["success"]:
            self.available_voices = response["voices"]
        else:
            self.available_voices = []
            QMessageBox.warning(self, "Warning", f"Could not retrieve voices for {tts_model}: {response.get('error', 'Unknown error')}")
        # Refresh the character table to show the new voices
        current_item = self.page_list_widget.currentItem()
        if current_item:
            page_id = current_item.data(Qt.ItemDataRole.UserRole)
            current_page_data = next((p for p in self.logic.project_data["pages"] if p["id"] == page_id), None)
            if current_page_data and current_page_data["mode"] == "Dialogue":
                self.update_character_table([d["character"] for d in current_page_data["dialogue"]])
            else:
                self.update_character_table([])

    def generate_audio(self):
        current_item = self.page_list_widget.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Warning", "Please import and select an image first.")
            return

        self.set_ui_enabled(False)
        self.statusBar().showMessage("Generating audio... Please wait.")

        page_id = current_item.data(Qt.ItemDataRole.UserRole)
        current_page_data = next((p for p in self.logic.project_data["pages"] if p["id"] == page_id), None)
        if not current_page_data:
            QMessageBox.critical(self, "Error", "Could not find page data.")
            self.set_ui_enabled(True)
            return

        tts_model = self.tts_model_switch.currentText()
        page_audio_segments = []
        audio_output_dir = os.path.join(self.current_project_folder or "temp_audio", "audio")
        os.makedirs(audio_output_dir, exist_ok=True)

        # Get character voice mappings from the table
        character_voice_map = {}
        for row in range(self.character_voice_table.rowCount()):
            char_item = self.character_voice_table.item(row, 0)
            voice_combo = self.character_voice_table.cellWidget(row, 1)
            if char_item and voice_combo:
                character_voice_map[char_item.text()] = voice_combo.currentText()

        if current_page_data["mode"] == "Narrator":
            text_to_synthesize = self.narrator_text_edit.toPlainText() # Get current text from UI
            if not text_to_synthesize:
                QMessageBox.warning(self, "Warning", "No narrator text to generate audio for.")
                self.set_ui_enabled(True)
                return
            
            voice_id = character_voice_map.get("讲述者", "标准女声") # Default to standard female voice
            audio_filename = f"{page_id}_narrator.mp3"
            output_path = os.path.join(audio_output_dir, audio_filename)

            response = self.logic.generate_audio_for_line(text_to_synthesize, voice_id, output_path, tts_model)
            if response["success"]:
                page_audio_segments.append(output_path)
                current_page_data["audio_path"] = output_path # Store generated audio path
            else:
                self.handle_error(response)
                self.set_ui_enabled(True)
                return
        else: # Dialogue Mode
            # Get current dialogue from UI
            current_dialogue = []
            for i in range(self.dialogue_view_layout.count()):
                line_widget = self.dialogue_view_layout.itemAt(i).widget()
                if line_widget:
                    char_combo = line_widget.findChild(QComboBox)
                    line_edit = line_widget.findChild(QTextEdit)
                    if char_combo and line_edit:
                        current_dialogue.append({"character": char_combo.currentText(), "line": line_edit.toPlainText()})

            if not current_dialogue:
                QMessageBox.warning(self, "Warning", "No dialogue to generate audio for.")
                self.set_ui_enabled(True)
                return

            for i, dialogue_line in enumerate(current_dialogue):
                character = dialogue_line["character"]
                text_to_synthesize = dialogue_line["line"]
                voice_id = character_voice_map.get(character, "标准女声") # Default to standard female voice
                audio_filename = f"{page_id}_{character}_{i}.mp3"
                output_path = os.path.join(audio_output_dir, audio_filename)

                response = self.logic.generate_audio_for_line(text_to_synthesize, voice_id, output_path, tts_model)
                if response["success"]:
                    page_audio_segments.append(output_path)
                    # Update dialogue entry with audio path
                    if i < len(current_page_data["dialogue"]):
                        current_page_data["dialogue"][i]["audio_path"] = output_path
                else:
                    self.handle_error(response)
                    self.set_ui_enabled(True)
                    return

        self.set_ui_enabled(True)
        self.statusBar().showMessage("Audio generation complete.", 5000)

        # Update project data with current settings
        self.logic.project_data["settings"]["llm_model"] = self.llm_model_switch.currentText()
        self.logic.project_data["settings"]["tts_model"] = self.tts_model_switch.currentText()
        self.logic.project_data["character_voices"] = character_voice_map

        # Auto-save after audio generation (P1 priority)
        if self.current_project_folder:
            self.logic.save_project(self.current_project_folder, self.logic.project_data)
            self.statusBar().showMessage(f"Audio generated and project auto-saved to {self.current_project_folder}", 5000)



    def save_project(self):
        if not self.logic.project_data["pages"]:
            QMessageBox.warning(self, "Warning", "No pages to save. Please import images first.")
            return

        # Prompt user for a directory to save the project
        project_folder = QFileDialog.getExistingDirectory(self, "Save Project As", "")
        if project_folder:
            self.set_ui_enabled(False)
            self.statusBar().showMessage("Saving project... Please wait.")
            
            # Update current project folder
            self.current_project_folder = project_folder

            # Save current text edits to project_data before saving
            current_item = self.page_list_widget.currentItem()
            if current_item:
                page_id = current_item.data(Qt.ItemDataRole.UserRole)
                current_page_data = next((p for p in self.logic.project_data["pages"] if p["id"] == page_id), None)
                if current_page_data:
                    if current_page_data["mode"] == "Narrator":
                        current_page_data["text"] = self.narrator_text_edit.toPlainText()
                    else:
                        # For dialogue, iterate through dialogue_view_layout to get current edits
                        updated_dialogue = []
                        for i in range(self.dialogue_view_layout.count()):
                            line_widget = self.dialogue_view_layout.itemAt(i).widget()
                            if line_widget:
                                char_combo = line_widget.findChild(QComboBox)
                                line_edit = line_widget.findChild(QTextEdit)
                                if char_combo and line_edit:
                                    updated_dialogue.append({
                                        "character": char_combo.currentText(),
                                        "line": line_edit.toPlainText()
                                    })
                        current_page_data["dialogue"] = updated_dialogue

            response = self.logic.save_project(project_folder, self.logic.project_data)
            self.set_ui_enabled(True)
            if response["success"]:
                self.statusBar().showMessage(f"Project saved to {project_folder}", 5000)
            else:
                QMessageBox.critical(self, "Error", f"Failed to save project: {response.get('error', 'Unknown error')}")

    def load_project(self):
        project_json_path, _ = QFileDialog.getOpenFileName(self, "Load Project", "", "Project Files (project.json)")
        if project_json_path:
            self.set_ui_enabled(False)
            self.statusBar().showMessage("Loading project... Please wait.")
            response = self.logic.load_project(project_json_path)
            self.set_ui_enabled(True)
            if response["success"]:
                self.current_project_folder = os.path.dirname(project_json_path)
                self.logic.project_data = response["data"]
                self.update_ui_from_project_data()
                self.statusBar().showMessage(f"Project loaded from {project_json_path}", 5000)
            else:
                QMessageBox.critical(self, "Error", f"Failed to load project: {response.get('error', 'Unknown error')}")

    def update_ui_from_project_data(self):
        self.page_list_widget.clear()
        for page_data in self.logic.project_data["pages"]:
            item = QListWidgetItem()
            item.setText(os.path.basename(page_data["original_image_path"]))
            item.setData(Qt.ItemDataRole.UserRole, page_data["id"])
            item.setIcon(QIcon(page_data["original_image_path"]))
            self.page_list_widget.addItem(item)
        if self.page_list_widget.count() > 0:
            self.page_list_widget.setCurrentRow(0)
        
        # Update LLM and TTS model switches
        self.llm_model_switch.setCurrentText(self.logic.project_data["settings"].get("llm_model", "Gemini"))
        self.tts_model_switch.setCurrentText(self.logic.project_data["settings"].get("tts_model", "MiniMax"))

        # Update character voices table
        characters = []
        if self.logic.project_data.get("pages"):
            # Use characters from the first page for initial display
            first_page = self.logic.project_data["pages"][0]
            if first_page.get("mode") == "Dialogue":
                characters = [d["character"] for d in first_page.get("dialogue", [])]
        voice_map = self.logic.project_data.get("character_voices", {})
        self.update_character_table(characters, voice_map)

    def export_audio(self):
        if not self.logic.project_data["pages"]:
            QMessageBox.warning(self, "Warning", "No pages in project to export audio.")
            return

        # Gather all audio paths from the project data
        all_audio_paths = []
        for page_data in self.logic.project_data["pages"]:
            if page_data["mode"] == "Narrator" and page_data.get("audio_path"):
                all_audio_paths.append(page_data["audio_path"])
            elif page_data["mode"] == "Dialogue":
                for dialogue_line in page_data.get("dialogue", []):
                    if dialogue_line.get("audio_path"):
                        all_audio_paths.append(dialogue_line["audio_path"])
        
        if not all_audio_paths:
            QMessageBox.warning(self, "Warning", "No audio files generated yet. Please generate audio for pages first.")
            return

        # Prompt user for save location for the final concatenated MP3
        output_file_path, _ = QFileDialog.getSaveFileName(self, "Export Full Audio As", "", "MP3 Files (*.mp3)")
        if output_file_path:
            self.set_ui_enabled(False)
            self.statusBar().showMessage("Concatenating audio files... Please wait.")
            response = self.logic.concatenate_audio_files(all_audio_paths, output_file_path)
            self.set_ui_enabled(True)
            if response["success"]:
                self.statusBar().showMessage(f"Full audio exported to {output_file_path}", 5000)
            else:
                QMessageBox.critical(self, "Error", f"Failed to export full audio: {response.get('error', 'Unknown error')}")
