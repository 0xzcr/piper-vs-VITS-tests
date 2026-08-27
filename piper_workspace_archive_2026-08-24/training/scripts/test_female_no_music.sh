#!/usr/bin/env bash
set -euo pipefail

REPO="/Users/umangsharma/Desktop/piper-vs-VITS-tests/piper_the_model/piper1-gpl"
MODEL="$REPO/voice_runs/female_no_music_50/female_no_music.onnx"
CONFIG="$REPO/voice_runs/female_no_music_50/config.json"
OUTPUT="$REPO/voice_runs/female_no_music_50/female_pause_test.wav"

TEXT="${*:-Harry, Ron, and Hermione entered the chamber quietly. They paused, listened, and waited... Would they return safely? Yes, but only after facing the darkness together.}"

printf '%s\n' "$TEXT" | "$REPO/.venv/bin/python" -m piper \
  -m "$MODEL" \
  -c "$CONFIG" \
  -f "$OUTPUT" \
  --sentence-silence 0.40

echo "Created: $OUTPUT"
