import os
import json
import shutil
import unittest
from PIL import Image
from core.logic import AppLogic

class TestAppLogic(unittest.TestCase):

    def setUp(self):
        """Set up a test project directory and a dummy image."""
        self.test_project_folder = "test_project"
        self.images_folder = os.path.join(self.test_project_folder, "images")
        self.audio_folder = os.path.join(self.test_project_folder, "audio")
        os.makedirs(self.images_folder, exist_ok=True)
        os.makedirs(self.audio_folder, exist_ok=True)

        # Create a dummy image
        self.dummy_image_path = os.path.join(self.images_folder, "test_image.png")
        img = Image.new('RGB', (100, 100), color = 'red')
        img.save(self.dummy_image_path)

        # Create a dummy config.json
        self.config_path = "config.json"
        with open(self.config_path, 'w') as f:
            json.dump({
                "GEMINI_API_KEY": "dummy_gemini_key",
                "DASHSCOPE_API_KEY": "dummy_dashscope_key",
                "MINIMAX_API_KEY": "dummy_minimax_key",
                "MINIMAX_GROUP_ID": "dummy_minimax_group_id"
            }, f)

        self.logic = AppLogic()

    def tearDown(self):
        """Clean up the test project directory and config file."""
        if os.path.exists(self.test_project_folder):
            shutil.rmtree(self.test_project_folder)
        if os.path.exists(self.config_path):
            os.remove(self.config_path)

    def test_01_generate_text(self):
        """Test text generation."""
        # This test will fail without valid API keys, so we check for the API key error.
        response = self.logic.generate_text_for_page(self.dummy_image_path, "Narrator", "Gemini")
        self.assertFalse(response["success"])
        self.assertIn("API key is not valid", response.get("error", ""))

    def test_02_generate_audio(self):
        """Test audio generation."""
        # This test will also fail without valid API keys.
        output_path = os.path.join(self.audio_folder, "test_audio.mp3")
        response = self.logic.generate_audio_for_line("hello", "male-001", output_path, "MiniMax")
        self.assertFalse(response["success"])
        self.assertIn("401", response.get("error", "")) # Expecting a 401 Unauthorized error

    def test_03_save_and_load_project(self):
        """Test saving and loading a project."""
        # Create dummy project data
        project_data = {
            "version": "0.6",
            "settings": {"llm_model": "Gemini", "tts_model": "MiniMax"},
            "pages": [
                {
                    "id": "page_1",
                    "original_image_path": self.dummy_image_path,
                    "mode": "Narrator",
                    "text": "This is a test.",
                    "dialogue": [],
                    "audio_path": ""
                }
            ],
            "character_voices": {"Narrator": "male-001"}
        }

        # Save the project
        save_response = self.logic.save_project(self.test_project_folder, project_data)
        self.assertTrue(save_response["success"])

        # Check if project file and image were saved
        project_json_path = os.path.join(self.test_project_folder, "project.json")
        self.assertTrue(os.path.exists(project_json_path))
        saved_image_path = os.path.join(self.test_project_folder, "images", "test_image.png")
        self.assertTrue(os.path.exists(saved_image_path))

        # Load the project
        load_response = self.logic.load_project(project_json_path)
        self.assertTrue(load_response["success"])
        self.assertEqual(load_response["data"]["pages"][0]["text"], "This is a test.")

    def test_04_concatenate_audio(self):
        """Test audio concatenation."""
        # Create dummy audio files
        from pydub import AudioSegment
        dummy_audio_1 = AudioSegment.silent(duration=1000) # 1 second
        dummy_audio_2 = AudioSegment.silent(duration=2000) # 2 seconds
        path1 = os.path.join(self.audio_folder, "dummy1.mp3")
        path2 = os.path.join(self.audio_folder, "dummy2.mp3")
        dummy_audio_1.export(path1, format="mp3")
        dummy_audio_2.export(path2, format="mp3")

        # Concatenate the files
        output_path = os.path.join(self.audio_folder, "combined.mp3")
        response = self.logic.concatenate_audio_files([path1, path2], output_path)
        self.assertTrue(response["success"])
        self.assertTrue(os.path.exists(output_path))

        # Check the duration of the combined file
        combined_audio = AudioSegment.from_mp3(output_path)
        self.assertAlmostEqual(combined_audio.duration_seconds, 3.0, delta=0.1)

if __name__ == '__main__':
    unittest.main()
