# core/logic.py - Core application logic

import os
import json
from . import services

class AppLogic:
    def __init__(self):
        self.project_data = {
            "version": "1.0",
            "images": [],
            "pages_data": {},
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
