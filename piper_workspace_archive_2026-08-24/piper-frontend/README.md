# Piper Voice Lab

From the repository root, after the setup in the main README:

```bash
.venv/bin/python piper_workspace_archive_2026-08-24/piper-frontend/server.py
```

Open <http://127.0.0.1:8765>. The server keeps each selected ONNX voice loaded after its first use and automatically discovers new voices under `prebuilt_voices/` and `voice_runs/`.
