import json
import os
import base64
import mimetypes
import google.generativeai as genai
from openai import OpenAI
from PIL import Image
from dotenv import load_dotenv

load_dotenv()

# --- Helper Functions ---

def encode_image_to_base64(image_path):
    """Encodes an image file to a base64 string."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def get_image_mime_type(image_path):
    """Gets the MIME type of an image file."""
    mime_type, _ = mimetypes.guess_type(image_path)
    return mime_type or 'application/octet-stream'

# --- LLM Service ---

def get_text_from_image(api_key: str, image_path: str, mode: str, model_name: str):
    if model_name == "Gemini":
        return get_text_from_image_gemini(api_key, image_path, mode)
    elif model_name == "Qwen3-VL":
        return get_text_from_image_qwen(image_path, mode)
    else:
        return {"success": False, "error": f"Unknown model: {model_name}"}

def get_text_from_image_gemini(api_key: str, image_path: str, mode: str):
    """
    Calls the Gemini Pro Vision API to get text from an image.
    """
    try:
        genai.configure(api_key=api_key)
        img = Image.open(image_path)
        model = genai.GenerativeModel('gemini-1.5-flash-latest')

        if mode == "Narrator":
            prompt = "You are a narrator for a children's picture book. Your task is to describe the scene in the image faithfully. Do not add any plot points or characters that are not explicitly shown in the image. Describe what you see in a simple and clear language, suitable for a children's book. The output should be in Chinese."
            response = model.generate_content([prompt, img], stream=False)
            response.resolve()
            return {"success": True, "text": response.text}
        else: # Dialogue Mode
            prompt = """You are a scriptwriter for an animated children's show. Analyze this image from a picture book. Identify the characters and the narrator. Extract the dialogue for each character and any narrative text. Provide the output as a single valid JSON object with two keys: "characters" (a list of all unique character names as strings) and "dialogue" (a list of objects, where each object has a "character" key and a "line" key). The language of the output text must be Chinese. Do not include any markdown formatting like ```json. Just output the raw JSON object."""
            response = model.generate_content([prompt, img], stream=False)
            response.resolve()
            
            json_text = response.text.strip().replace("```json", "").replace("```", "").strip()
            
            data = json.loads(json_text)
            return {"success": True, "characters": data.get("characters", []), "dialogue": data.get("dialogue", [])}

    except Exception as e:
        print(f"[Gemini API Error] {e}")
        return {"success": False, "error": str(e)}

def get_text_from_image_qwen(image_path: str, mode: str):
    """
    Calls the Qwen-VL API (OpenAI compatible) to get text from an image.
    """
    try:
        api_key = os.environ.get("DASHSCOPE_API_KEY")
        if not api_key:
            return {"success": False, "error": "DASHSCOPE_API_KEY environment variable not set."}

        base64_image = encode_image_to_base64(image_path)
        mime_type = get_image_mime_type(image_path)

        client = OpenAI(
            api_key=api_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )

        if mode == "Narrator":
            prompt = "You are a narrator for a children's picture book. Your task is to describe the scene in the image faithfully. Do not add any plot points or characters that are not explicitly shown in the image. Describe what you see in a simple and clear language, suitable for a children's book. The output should be in Chinese."
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{base64_image}",
                            },
                        },
                    ],
                }
            ]
            response = client.chat.completions.create(
                model="qwen-vl-plus",
                messages=messages,
            )
            return {"success": True, "text": response.choices[0].message.content}
        else: # Dialogue Mode
            prompt = """You are a scriptwriter for an animated children's show. Analyze this image from a picture book. Identify the characters and the narrator. Extract the dialogue for each character and any narrative text. Provide the output as a single valid JSON object with two keys: "characters" (a list of all unique character names as strings) and "dialogue" (a list of objects, where each object has a "character" key and a "line" key). The language of the output text must be Chinese. Do not include any markdown formatting like ```json. Just output the raw JSON object."""
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{base64_image}",
                            },
                        },
                    ],
                }
            ]
            response = client.chat.completions.create(
                model="qwen-vl-plus",
                messages=messages,
            )
            json_text = response.choices[0].message.content.strip().replace("```json", "").replace("```", "").strip()
            data = json.loads(json_text)
            return {"success": True, "characters": data.get("characters", []), "dialogue": data.get("dialogue", [])}

    except Exception as e:
        print(f"[Qwen API Error] {e}")
        return {"success": False, "error": str(e)}

# --- TTS Service ---

def synthesize_speech(api_key: str, text: str, voice_id: str, output_path: str):
    """
    Simulates calling a TTS API (e.g., MiniMax) to generate audio.
    This part is still a mock-up.
    """
    print(f"[TTS Call] Synthesizing '{text}' with voice '{voice_id}'...")
    import time
    time.sleep(1) # Simulate audio generation
    
    try:
        with open(output_path, 'w') as f:
            f.write(f"This is a dummy audio file for the text: {text}")
        print(f"[TTS Call] Audio saved to {output_path}")
        return {"success": True, "path": output_path}
    except Exception as e:
        print(f"[TTS Call] Error: {e}")
        return {"success": False, "error": str(e)}
