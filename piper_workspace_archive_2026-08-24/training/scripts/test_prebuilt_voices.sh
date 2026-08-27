#!/usr/bin/env bash
set -euo pipefail

REPO="/Users/umangsharma/Desktop/piper-vs-VITS-tests/piper_the_model/piper1-gpl"
VOICE_ROOT="$REPO/prebuilt_voices"
OUT="$REPO/prebuilt_voice_tests"
TEXT="${*:-Hello, and welcome! This is a test of pauses, commas, questions, and clear pronunciation. Can you hear every word? The quick brown fox jumps over the lazy dog.}"

mkdir -p "$OUT"

printf '%s\n' "$TEXT" | "$REPO/.venv/bin/python" -m piper \
  -m "$VOICE_ROOT/female_lessac_high/en_US-lessac-high.onnx" \
  -c "$VOICE_ROOT/female_lessac_high/en_US-lessac-high.onnx.json" \
  -f "$OUT/en_US-lessac-high-test.wav" \
  --sentence-silence 0.25

printf '%s\n' "$TEXT" | "$REPO/.venv/bin/python" -m piper \
  -m "$VOICE_ROOT/male_hfc_medium/en_US-hfc_male-medium.onnx" \
  -c "$VOICE_ROOT/male_hfc_medium/en_US-hfc_male-medium.onnx.json" \
  -f "$OUT/en_US-hfc_male-medium-test.wav" \
  --sentence-silence 0.25

echo "Created:"
echo "  $OUT/en_US-lessac-high-test.wav"
echo "  $OUT/en_US-hfc_male-medium-test.wav"
