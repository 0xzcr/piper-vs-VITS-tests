#!/usr/bin/env bash
set -euo pipefail

REPO="/Users/umangsharma/Desktop/piper-vs-VITS-tests/piper_the_model/piper1-gpl"
ROOT="$REPO/prebuilt_voices"
OUT="$REPO/prebuilt_voice_tests/hard_sentences"
PYTHON="$REPO/.venv/bin/python"
mkdir -p "$OUT"

sentences=(
  "Though the moon withdraws behind the clouds, the nightingale continues its melancholy refrain; who, then, shall dare declare that silence has conquered song?"
  "Whilst twelve bewildered philosophers questioned the paradox, a quiet voice replied, 'Truth may be uncertain, but curiosity must never cease.'"
  "Had I but known what fate had fashioned beyond the mist, I would have ventured forth—fearful, perhaps, yet resolute."
  "The azure twilight descended gently over the ancient monastery, where whispered prayers, distant bells, and rustling leaves merged into one mysterious harmony."
  "At precisely 3:45 p.m., the quick-witted scribe juxtaposed six Byzantine axioms with Shakespeare's most perplexing soliloquy."
)

for i in "${!sentences[@]}"; do
  printf '%s\n' "${sentences[$i]}" | "$PYTHON" -m piper \
    -m "$ROOT/female_lessac_high/en_US-lessac-high.onnx" \
    -f "$OUT/female-hard-$((i + 1)).wav" \
    --sentence-silence 0.40

  printf '%s\n' "${sentences[$i]}" | "$PYTHON" -m piper \
    -m "$ROOT/male_hfc_medium/en_US-hfc_male-medium.onnx" \
    -f "$OUT/male-hard-$((i + 1)).wav" \
    --sentence-silence 0.40
done

echo "Created hard-sentence tests in: $OUT"
