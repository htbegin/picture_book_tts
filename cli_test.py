
import os
import json
import argparse
import shutil
from core.logic import AppLogic

def run_test(image_path, mode, llm_model, tts_model, output_dir, voice):
    """
    Runs an end-to-end test of the core application logic.
    """
    print("--- Starting Core Logic Test ---")

    # 1. Initialization
    print("\n[Step 1] Initializing AppLogic and preparing output directory...")
    if not os.path.exists(image_path):
        print(f"Error: Image path not found at {image_path}")
        return

    logic = AppLogic()
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
    os.makedirs(output_dir, exist_ok=True)
    print(f"Output will be saved in: {os.path.abspath(output_dir)}")

    # Check for API keys
    if not logic.api_keys:
        print("\nError: config.json not found or empty.")
        print("Please create a 'config.json' file in the root directory with your API keys, for example:")
        print(""")
{
    "GEMINI_API_KEY": "your_gemini_key",
    "DASHSCOPE_API_KEY": "your_dashscope_key",
    "MINIMAX_API_KEY": "your_minimax_key",
    "MINIMAX_GROUP_ID": "your_minimax_group_id"
}
        """)
        return

    # 2. Text Generation
    print(f"\n[Step 2] Generating text from image using {llm_model} in {mode} mode...")
    text_gen_response = logic.generate_text_for_page(image_path, mode, llm_model)

    if not text_gen_response.get("success"):
        print(f"Error during text generation: {text_gen_response.get('error')}")
        return

    generated_text_content = ""
    if mode == "Narrator":
        generated_text = text_gen_response.get("text", "")
        print(f"  - Generated Narrator Text: {generated_text}")
        generated_text_content = generated_text
    else: # Dialogue
        generated_dialogue = text_gen_response.get("dialogue", [])
        print("  - Generated Dialogue:")
        for line in generated_dialogue:
            print(f"    - {line['character']}: {line['line']}")
        generated_text_content = json.dumps(generated_dialogue, indent=4, ensure_ascii=False)

    text_output_path = os.path.join(output_dir, "generated_text.txt")
    with open(text_output_path, 'w', encoding='utf-8') as f:
        f.write(generated_text_content)
    print(f"  - Saved generated text to {text_output_path}")

    # 3. Audio Generation
    print(f"\n[Step 3] Generating audio from text using {tts_model}...")
    audio_paths = []
    if mode == "Narrator":
        audio_output_path = os.path.join(output_dir, "narrator.mp3")
        audio_gen_response = logic.generate_audio_for_line(generated_text, voice, audio_output_path, tts_model)
        if not audio_gen_response.get("success"):
            print(f"Error during audio generation: {audio_gen_response.get('error')}")
            return
        audio_paths.append(audio_output_path)
        print(f"  - Generated narrator audio at: {audio_output_path}")
    else: # Dialogue
        for i, line in enumerate(generated_dialogue):
            audio_output_path = os.path.join(output_dir, f"dialogue_{i}_{line['character']}.mp3")
            audio_gen_response = logic.generate_audio_for_line(line['line'], voice, audio_output_path, tts_model)
            if not audio_gen_response.get("success"):
                print(f"Error during audio generation for \"{line['line']}\": {audio_gen_response.get('error')}")
                return
            audio_paths.append(audio_output_path)
            print(f"  - Generated dialogue audio at: {audio_output_path}")

    if not audio_paths:
        print("No audio files were generated.")
        return

    # 4. Project Saving
    print("\n[Step 4] Testing Project Save...")
    project_dir = os.path.join(output_dir, "test_project")
    project_data = {
        "pages": [{
            "original_image_path": image_path,
            "text": generated_text if mode == "Narrator" else "",
            "dialogue": generated_dialogue if mode == "Dialogue" else [],
        }],
        # Add other necessary project data fields
    }
    save_response = logic.save_project(project_dir, project_data)
    if not save_response.get("success"):
        print(f"Error saving project: {save_response.get('error')}")
        return
    print(f"  - Project saved successfully to: {project_dir}")

    # 5. Project Loading
    print("\n[Step 5] Testing Project Load...")
    project_json_path = os.path.join(project_dir, "project.json")
    load_response = logic.load_project(project_json_path)
    if not load_response.get("success"):
        print(f"Error loading project: {load_response.get('error')}")
        return
    print("  - Project loaded successfully.")
    # Simple verification
    assert load_response['data']['pages'][0]['original_image_path'] is not None
    print("  - Project data verification passed.")

    # 6. Audio Concatenation
    print("\n[Step 6] Testing Audio Concatenation...")
    if len(audio_paths) > 1:
        concatenated_audio_path = os.path.join(output_dir, "combined_audio.mp3")
        concat_response = logic.concatenate_audio_files(audio_paths, concatenated_audio_path)
        if not concat_response.get("success"):
            print(f"Error concatenating audio: {concat_response.get('error')}")
            return
        print(f"  - Audio files concatenated successfully to: {concatenated_audio_path}")
    else:
        print("  - Skipping concatenation test (only one audio file).")

    print("\n--- Test Completed Successfully ---")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Command-line test runner for Picture Book TTS Generator.")
    parser.add_argument("--image", type=str, required=True, help="Path to the test image file.")
    parser.add_argument("--mode", type=str, choices=['Narrator', 'Dialogue'], default='Narrator', help="Text generation mode.")
    parser.add_argument("--llm-model", type=str, choices=['Gemini', 'Qwen3-VL'], default='Gemini', help="LLM model to use.")
    parser.add_argument("--tts-model", type=str, choices=['MiniMax', 'Edge TTS'], default='MiniMax', help="TTS model to use.")
    parser.add_argument("--output-dir", type=str, default="test_output", help="Directory to save test artifacts.")
    parser.add_argument("--voice", type=str, default="male-001", help="Voice ID to use for TTS generation (e.g., for MiniMax).")

    args = parser.parse_args()

    run_test(args.image, args.mode, args.llm_model, args.tts_model, args.output_dir, args.voice)
