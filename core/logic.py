# core/logic.py - Core application logic

import os
from . import services

class AppLogic:
    def __init__(self):
        self.project_data = {
            "version": "1.0",
            "images": [],
            "pages_data": {},
            "character_voices": {}
        }
        self.api_key = os.environ.get('GEMINI_API_KEY')
        if not self.api_key:
            print("WARNING: GEMINI_API_KEY environment variable not set. API calls will fail.")

    def generate_text_for_page(self, image_path, mode, model_name):
        """Calls the service to generate text and returns the structured data."""
        if model_name == "Gemini" and not self.api_key:
            return {"success": False, "error": "GEMINI_API_KEY is not configured."}
        
        # The API key for Qwen is handled within the service layer

        response = services.get_text_from_image(self.api_key, image_path, mode, model_name)
        return response

    def generate_audio_for_line(self, text, voice_id, output_path):
        """Calls the service to generate a single audio file."""
        response = services.synthesize_speech(self.api_key, text, voice_id, output_path)
        return response
