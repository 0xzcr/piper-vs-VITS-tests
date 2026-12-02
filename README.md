# Piper vs VITS tests

Local speech-synthesis experiments for Piper’s VITS-based trainer and browser
inference labs.

## Run the labs

Clone with the Piper submodule, then set up one environment for both labs:

```bash
git clone --recursive https://github.com/0xzcr/piper-vs-VITS-tests && cd piper-vs-VITS-tests
python3 -m venv .venv && .venv/bin/pip install piper-tts pypdf kokoro-onnx soundfile
```

Voice weights aren't committed (they're 60–110 MB each). Download the ones you want next to their `.onnx.json` configs:

```bash
LAB=piper_workspace_archive_2026-08-24
HF=https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US
curl -fL $HF/hfc_male/medium/en_US-hfc_male-medium.onnx -o $LAB/piper-frontend/prebuilt_voices/male_hfc_medium/en_US-hfc_male-medium.onnx
curl -fL $HF/lessac/high/en_US-lessac-high.onnx -o $LAB/piper-frontend/prebuilt_voices/female_lessac_high/en_US-lessac-high.onnx

mkdir -p $LAB/kokoro-frontend/kokoro_models
KO=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
curl -fL $KO/kokoro-v1.0.int8.onnx -o $LAB/kokoro-frontend/kokoro_models/kokoro-v1.0.int8.onnx
curl -fL $KO/voices-v1.0.bin -o $LAB/kokoro-frontend/kokoro_models/voices-v1.0.bin
```

Start a lab:

```bash
.venv/bin/python $LAB/piper-frontend/server.py          # Piper:  http://127.0.0.1:8765
.venv/bin/python $LAB/kokoro-frontend/kokoro_server.py  # Kokoro: http://127.0.0.1:8766
```

The Piper lab finds every `.onnx` under `prebuilt_voices/` and `voice_runs/`. Voices trained with the scripts in `training/` go into `voice_runs/`. Both labs read selectable-text PDFs and narrate them chapter by chapter.

## Training data

Single-speaker English datasets in `testing_data/`, each with its transcripts. The three variants of each voice hold the same recordings, cut and cleaned differently:

| Dataset | Clips | Minutes |
|---|---|---|
| female_clean_v3 | 999 | 47.2 |
| female_final | 436 | 47.2 |
| female_no_music | 436 | 47.2 |
| male_clean_v3 | 662 | 41.4 |
| male_final | 373 | 41.4 |
| male_no_music | 373 | 41.4 |

`piper_workspace_archive_2026-08-24/modified/` holds the changes made to Piper's VITS trainer (checkpointing, ONNX export, dataset loading). `training/scripts/` prepares datasets (Whisper or caption alignment, PDF chunking), trains and exports voices, and renders the test sentences.

## Layout

- `piper_the_model/piper1-gpl/` — Piper source and VITS trainer submodule.
- `testing_data/` — female and male training datasets plus transcripts.
- `piper_workspace_archive_2026-08-24/` — local checkpoints, exported voices,
  generated audio, scripts, and the two browser labs.
- `results/` — listening-test notes (to be written).

PDF extraction and chapter narration live in each lab’s `*_server.py`.
