#!/bin/bash

# This script runs an end-to-end test using the Gemini LLM and the MiniMax TTS service.

# Ensure the script is executable by running: chmod +x test_gemini_minimax.sh

# Set default voice for MiniMax
VOICE_ID="male-qn-jingying"

# --- Script Start ---

echo "Starting test with Gemini and MiniMax..."

python cli_test.py \
    --image test_data/01.png \
    --mode Narrator \
    --llm-model Gemini \
    --tts-model MiniMax \
    --voice "$VOICE_ID" \
    --output-dir test_output_gemini_minimax

# Check the exit code of the python script
if [ $? -eq 0 ]; then
    echo ""
    echo "Test script finished successfully."
    echo "Check the 'test_output_gemini_minimax' directory for results."
else
    echo ""
    echo "Test script failed. Please check the error messages above."
fi
