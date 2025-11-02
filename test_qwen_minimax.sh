#!/bin/bash

# This script runs an end-to-end test using the Qwen3-VL LLM and the MiniMax TTS service.

# Ensure the script is executable by running: chmod +x test_qwen_minimax.sh

# Set default voice for MiniMax, can be overridden by passing a different --voice argument
VOICE_ID="male-qn-jingying"

# --- Script Start ---

echo "Starting test with Qwen3-VL and MiniMax..."

python cli_test.py \
    --image test_data/02.png \
    --mode Narrator \
    --llm-model Qwen3-VL \
    --tts-model MiniMax \
    --voice "$VOICE_ID" \
    --output-dir test_output_qwen_minimax

# Check the exit code of the python script
if [ $? -eq 0 ]; then
    echo ""
    echo "Test script finished successfully."
    echo "Check the 'test_output_qwen_minimax' directory for results."
else
    echo ""
    echo "Test script failed. Please check the error messages above."
fi
