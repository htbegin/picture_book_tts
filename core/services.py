import json
import os
import base64
import mimetypes
import google.generativeai as genai
from openai import OpenAI
from PIL import Image
from dotenv import load_dotenv
import requests
import asyncio
import edge_tts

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
        return get_text_from_image_qwen(api_key, image_path, mode)
    else:
        return {"success": False, "error": f"Unknown model: {model_name}"}

def get_text_from_image_gemini(api_key: str, image_path: str, mode: str):
    """
    Calls the Gemini Pro Vision API to get text from an image.
    """
    try:
        genai.configure(api_key=api_key)
        img = Image.open(image_path)
        model = genai.GenerativeModel('gemini-2.5-flash-lite')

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

def get_text_from_image_qwen(api_key: str, image_path: str, mode: str):
    """
    Calls the Qwen-VL API (OpenAI compatible) to get text from an image.
    """
    try:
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

def get_voices(tts_model_name: str, api_key: dict = None):
    if tts_model_name == "MiniMax":
        return get_voices_minimax(api_key)
    elif tts_model_name == "Edge TTS":
        return get_voices_edge_tts()
    else:
        return {"success": False, "error": f"Unknown TTS model: {tts_model_name}"}

async def get_voices_edge_tts_async():
    voices = await edge_tts.VoicesManager.create()
    return voices.find(Gender="Female", Language="zh-CN") # Example filter

def get_voices_edge_tts():
    try:
        voices = asyncio.run(get_voices_edge_tts_async())
        voice_names = [v["Name"] for v in voices]
        return {"success": True, "voices": voice_names}
    except Exception as e:
        print(f"[Edge TTS Error] {e}")
        return {"success": False, "error": str(e)}

def get_voices_minimax(api_key_dict: dict):
    # This is a mock implementation as I don't have a real API key.
    # In a real implementation, you would make an API call to MiniMax to get the voices.
    mock_voices = ["male-001", "female-001", "child-001", "female-002", "male-002"]
    return {"success": True, "voices": mock_voices}

def synthesize_speech(tts_model_name: str, api_key: str, text: str, voice_id: str, output_path: str):
    if tts_model_name == "MiniMax":
        return synthesize_speech_minimax(api_key, text, voice_id, output_path)
    elif tts_model_name == "Edge TTS":
        return synthesize_speech_edge_tts(text, voice_id, output_path)
    else:
        return {"success": False, "error": f"Unknown TTS model: {tts_model_name}"}

def synthesize_speech_minimax(api_key_dict: dict, text: str, voice_id: str, output_path: str):
    """
    Calls the MiniMax TTS API to generate audio.
    """
    try:
        api_key = api_key_dict.get("api_key")
        group_id = api_key_dict.get("group_id")
        if not api_key or not group_id:
            return {"success": False, "error": "MiniMax API Key or Group ID not configured."}

        url = f"https://api.minimax.chat/v1/t2a_v2?GroupId={group_id}"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        # Debugging prints
        print("--- MiniMax TTS Debug Info ---")
        print(f"Request URL: {url}")
        print(f"API Key Length: {len(api_key)}")
        print(f"API Key (first 4): {api_key[:4]}")
        print(f"API Key (last 4): {api_key[-4:]}")
        print("-----------------------------")

        payload = {
            "model": "speech-02-turbo", # Using the model from previous step, example uses speech-2.6-turbo
            "text": text,
            "timbre_weights": [
                {
                    "voice_id": voice_id,
                    "weight": 100
                }
            ],
            "voice_setting": {
                "voice_id": "",
                "speed": 1.0,
                "pitch": 0,
                "vol": 1.0
            },
            "audio_setting": {
                "sample_rate": 16000,
                "bitrate": 128000,
                "format": "mp3"
            }
        }

        response = requests.post(url, headers=headers, data=json.dumps(payload))
        response.raise_for_status()

        response_json = response.json()
        if response_json.get("base_resp", {}).get("status_code") == 0:
            audio_base64 = response_json.get("data", {}).get("audio")
            if audio_base64:
                audio_data = base64.b64decode(audio_base64)
                with open(output_path, "wb") as f:
                    f.write(audio_data)
                print(f"[MiniMax TTS] Audio saved to {output_path}")
                return {"success": True, "path": output_path}
            else:
                return {"success": False, "error": "MiniMax API response did not contain audio data."}
        else:
            print("[MiniMax TTS] Unexpected response content type:", response.headers.get('Content-Type'))
            print("[MiniMax TTS] Response text:", response.text)
            return {"success": False, "error": f"MiniMax API error: {response.text}"}

    except requests.exceptions.RequestException as e:
        print(f"[MiniMax TTS Error] {e}")
        return {"success": False, "error": str(e)}
    except Exception as e:
        print(f"[MiniMax TTS Error] {e}")
        return {"success": False, "error": str(e)}

async def synthesize_speech_edge_tts_async(text: str, voice_id: str, output_path: str):
    """
    Calls the Edge TTS to generate audio (async version).
    """
    try:
        communicate = edge_tts.Communicate(text, voice_id)
        await communicate.save(output_path)
        print(f"[Edge TTS] Audio saved to {output_path}")
        return {"success": True, "path": output_path}
    except Exception as e:
        print(f"[Edge TTS Error] {e}")
        return {"success": False, "error": str(e)}

def synthesize_speech_edge_tts(text: str, voice_id: str, output_path: str):
    """
    Wrapper for async Edge TTS function.
    """
    return asyncio.run(synthesize_speech_edge_tts_async(text, voice_id, output_path))
