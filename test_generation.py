
import os
import sys
from dotenv import load_dotenv

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import services

def test_image_generation():
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY not found in .env file.")
        return

    image_path = "/home/htbegin/picture_book_tts/test_data/02.png"
    if not os.path.exists(image_path):
        print(f"Error: Test image not found at {image_path}")
        return

    print(f"Testing with image: {image_path}")
    result = services.get_text_from_image(api_key, image_path, mode="Narrator")

    print("\n--- API Response ---")
    if result and result.get("success"):
        print("Success!")
        print("Generated Text:", result.get("text"))
    else:
        print("Failed.")
        print("Error:", result.get("error"))
print("--------------------")

if __name__ == "__main__":
    test_image_generation()
