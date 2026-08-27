# Piper Voice Lab

From the Piper repository root:

```bash
source .venv/bin/activate
PYTHONPATH=src python web_tts/server.py
```

Open <http://127.0.0.1:8765>. The server keeps each selected ONNX voice loaded after its first use and automatically discovers new voices under `prebuilt_voices/` and `voice_runs/`.
