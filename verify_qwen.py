import os
import sys
import base64
import mimetypes
from openai import OpenAI
from dotenv import load_dotenv

def encode_image_to_base64(image_path):
    """Encodes an image file to a base64 string."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def get_image_mime_type(image_path):
    """Gets the MIME type of an image file."""
    mime_type, _ = mimetypes.guess_type(image_path)
    return mime_type or 'application/octet-stream'

def verify_qwen_vl_openai_compatible(local_image_path: str):
    """
    Verifies the Qwen-VL API (OpenAI compatible) by sending a request with a local image.
    """
    load_dotenv()
    api_key = os.environ.get("DASHSCOPE_API_KEY")
    if not api_key:
        print("Please set the DASHSCOPE_API_KEY environment variable.")
        return

    if not os.path.exists(local_image_path):
        print(f"Error: Local image file not found at {local_image_path}")
        return

    base64_image = encode_image_to_base64(local_image_path)
    mime_type = get_image_mime_type(local_image_path)

    client = OpenAI(
        api_key=api_key,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "图中描绘的是什么景象?"},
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
        model="qwen3-vl-plus",
        messages=messages,
    )
    print(response.choices[0].message.content)

if __name__ == "__main__":
    # IMPORTANT: Replace with the absolute path to your local image file
    # Example for Linux/macOS: "/home/user/pictures/my_image.jpg"
    # Example for Windows: "C:/Users/user/Pictures/my_image.jpg"
    print("Please provide the absolute path to a local image file for testing.")
    verify_qwen_vl_openai_compatible(sys.argv[1])
