# Piper vs VITS tests

Local speech-synthesis experiments for Piper’s VITS-based trainer and browser
inference labs.

## Run the labs

Both labs use the archived environment and assets:

```bash
cd /Users/umangsharma/Desktop/piper-vs-VITS-tests

PYTHONPATH=piper_the_model/piper1-gpl/src \
  piper_workspace_archive_2026-08-24/training/.venv/bin/python \
  piper_workspace_archive_2026-08-24/piper-frontend/server.py
```

Piper: <http://127.0.0.1:8765>

```bash
cd /Users/umangsharma/Desktop/piper-vs-VITS-tests
piper_workspace_archive_2026-08-24/training/.venv/bin/python \
  piper_workspace_archive_2026-08-24/kokoro-frontend/kokoro_server.py
```

Kokoro: <http://127.0.0.1:8766>

## Layout

- `piper_the_model/piper1-gpl/` — Piper source and VITS trainer submodule.
- `testing_data/` — female and male training datasets plus transcripts.
- `piper_workspace_archive_2026-08-24/` — local checkpoints, exported voices,
  generated audio, scripts, and the two browser labs.
- `results/` — benchmark notes and results.

PDF extraction and chapter narration live in each lab’s `*_server.py`.
