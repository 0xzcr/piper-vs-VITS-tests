#!/usr/bin/env bash
set -euo pipefail

REPO="/Users/umangsharma/Desktop/piper-vs-VITS-tests/piper_the_model/piper1-gpl"
DATA_ROOT="/Users/umangsharma/Desktop/piper-vs-VITS-tests/testing_data"
BASE_CKPT="$REPO/checkpoints/lessac-medium-clean2.ckpt"

train_one() {
  local name="$1" voice="$2" data="$3"
  local run="$REPO/voice_runs/${name}_50"
  mkdir -p "$run/cache"
  "$REPO/.venv/bin/python" -m piper.train fit \
    --clean_checkpoint \
    --ckpt_path "$BASE_CKPT" \
    --data.voice_name "$voice" \
    --data.csv_path "$data/metadata.csv" \
    --data.audio_dir "$data" \
    --data.espeak_voice en-us \
    --data.cache_dir "$run/cache" \
    --data.config_path "$run/config.json" \
    --model.sample_rate 22050 \
    --data.batch_size 12 \
    --data.num_workers 4 \
    --data.trim_silence false \
    --model.mos_metric none \
    --trainer.accelerator mps \
    --trainer.devices 1 \
    --trainer.max_epochs 50 \
    --trainer.log_every_n_steps 10 \
    --trainer.default_root_dir "$run" \
    --seed_everything 0
}

best_checkpoint() {
  "$REPO/.venv/bin/python" - "$1" <<'PY'
import pathlib, re, sys
files = list(pathlib.Path(sys.argv[1]).rglob("epoch=*-val_mel=*.ckpt"))
if not files:
    raise SystemExit("No validation checkpoint found")
print(min(files, key=lambda p: float(re.search(r"val_mel=([0-9]+\.[0-9]+)", p.name).group(1))))
PY
}

train_one female_no_music "Custom Female Voice No Music" "$DATA_ROOT/female_no_music"
female_ckpt="$(best_checkpoint "$REPO/voice_runs/female_no_music_50")"
"$REPO/.venv/bin/python" -m piper.train.export_onnx \
  --checkpoint "$female_ckpt" \
  --output-file "$REPO/voice_runs/female_no_music_50/female_no_music.onnx"

train_one male_no_music "Custom Male Voice No Music" "$DATA_ROOT/male_no_music"
male_ckpt="$(best_checkpoint "$REPO/voice_runs/male_no_music_50")"
"$REPO/.venv/bin/python" -m piper.train.export_onnx \
  --checkpoint "$male_ckpt" \
  --output-file "$REPO/voice_runs/male_no_music_50/male_no_music.onnx"

echo "Female checkpoint: $female_ckpt"
echo "Female ONNX: $REPO/voice_runs/female_no_music_50/female_no_music.onnx"
echo "Male checkpoint: $male_ckpt"
echo "Male ONNX: $REPO/voice_runs/male_no_music_50/male_no_music.onnx"
