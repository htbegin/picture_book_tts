# core/logic.py - Core application logic

import os
import json
import shutil
from pydub import AudioSegment
from . import services

class AppLogic:
    def __init__(self):
        self.project_data = {
            "version": "0.6",
            "settings": {
                "llm_model": "Gemini",
                "tts_model": "MiniMax"
            },
            "pages": [], # List of page data, each containing image_path, mode, text/dialogue, audio_path
            "character_voices": {}
        }
        self.api_keys = self._load_api_keys_from_config()

    def _load_api_keys_from_config(self):
        config_file = "config.json"
        if os.path.exists(config_file):
            with open(config_file, 'r') as f:
                return json.load(f)
        return {}

    def update_api_keys(self, new_keys):
        self.api_keys.update(new_keys)

    def save_project(self, project_folder: str, project_data: dict):
        try:
            # Create project folder structure
            os.makedirs(os.path.join(project_folder, "images"), exist_ok=True)
            os.makedirs(os.path.join(project_folder, "audio"), exist_ok=True)

            # Copy images and update paths
            for page in project_data["pages"]:
                original_image_path = page["original_image_path"]
                image_filename = os.path.basename(original_image_path)
                new_image_path = os.path.join(project_folder, "images", image_filename)
                shutil.copy(original_image_path, new_image_path)
                page["image_path"] = os.path.join("images", image_filename) # Store relative path
                # Clear original_image_path as it's no longer needed for saving
                del page["original_image_path"]

            # Save project.json
            project_json_path = os.path.join(project_folder, "project.json")
            with open(project_json_path, 'w') as f:
                json.dump(project_data, f, indent=4)
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def load_project(self, project_json_path: str):
        try:
            with open(project_json_path, 'r') as f:
                loaded_data = json.load(f)
            
            # Reconstruct absolute image paths for UI
            project_folder = os.path.dirname(project_json_path)
            for page in loaded_data["pages"]:
                relative_image_path = page["image_path"]
                page["original_image_path"] = os.path.join(project_folder, relative_image_path)

            self.project_data = loaded_data
            return {"success": True, "data": loaded_data}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def concatenate_audio_files(self, audio_file_paths: list, output_path: str):
        """
        Concatenates a list of audio files into a single MP3 file.
        """
        try:
            combined_audio = AudioSegment.empty()
            for audio_path in audio_file_paths:
                if os.path.exists(audio_path):
                    # Assume all audio files are mp3 for now
                    segment = AudioSegment.from_mp3(audio_path)
                    combined_audio += segment
                else:
                    print(f"Warning: Audio file not found: {audio_path}")
            
            combined_audio.export(output_path, format="mp3")
            return {"success": True, "path": output_path}
        except Exception as e:
            print(f"[Audio Concatenation Error] {e}")
            return {"success": False, "error": str(e)}

    def get_available_voices(self, tts_model_name: str):
        """Gets the available voices for a given TTS model."""
        api_key = None
        if tts_model_name == "MiniMax":
            api_key = {
                "api_key": self.api_keys.get('MINIMAX_API_KEY'),
                "group_id": self.api_keys.get('MINIMAX_GROUP_ID')
            }
        
        return services.get_voices(tts_model_name, api_key)

    def generate_text_for_page(self, image_path, mode, model_name):
        """Calls the service to generate text and returns the structured data."""
        api_key = None
        if model_name == "Gemini":
            api_key = self.api_keys.get('GEMINI_API_KEY')
            if not api_key:
                return {"success": False, "error": "Gemini API Key is not configured in settings."}
        elif model_name == "Qwen3-VL":
            api_key = self.api_keys.get('DASHSCOPE_API_KEY')
            if not api_key:
                return {"success": False, "error": "DashScope API Key (for Qwen3-VL) is not configured in settings."}
        
        response = services.get_text_from_image(api_key, image_path, mode, model_name)
        return response

    def generate_audio_for_line(self, text, voice_id, output_path, tts_model_name):
        """Calls the service to generate a single audio file."""
        api_key = None
        if tts_model_name == "MiniMax":
            api_key = self.api_keys.get('MINIMAX_API_KEY')
            if not api_key:
                return {"success": False, "error": "MiniMax API Key is not configured in settings."}
            # MiniMax also needs Group ID
            group_id = self.api_keys.get('MINIMAX_GROUP_ID') # Assuming Group ID is also stored in settings
            if not group_id:
                return {"success": False, "error": "MiniMax Group ID is not configured in settings."}
            # Pass group_id as part of api_key for now, will refactor services.py to handle it
            api_key = {"api_key": api_key, "group_id": group_id}
        elif tts_model_name == "Edge TTS":
            # Edge TTS does not require an API key
            pass
        else:
            return {"success": False, "error": f"Unknown TTS model: {tts_model_name}"}
        
        response = services.synthesize_speech(tts_model_name, api_key, text, voice_id, output_path)
        return response
