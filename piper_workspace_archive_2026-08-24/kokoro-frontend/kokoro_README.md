# Kokoro Voice Lab

Install the runtime and download the two model assets:

From the repository root:

```bash
.venv/bin/pip install -U kokoro-onnx soundfile pypdf
mkdir -p piper_workspace_archive_2026-08-24/kokoro-frontend/kokoro_models
curl -fL https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx -o piper_workspace_archive_2026-08-24/kokoro-frontend/kokoro_models/kokoro-v1.0.int8.onnx
curl -fL https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin -o piper_workspace_archive_2026-08-24/kokoro-frontend/kokoro_models/voices-v1.0.bin
.venv/bin/python piper_workspace_archive_2026-08-24/kokoro-frontend/kokoro_server.py
```

Open <http://127.0.0.1:8766>. The bundled voice pack contains 54 Kokoro voices. The int8 model is selected for fast local inference; use the fp16 or full model in the same folder if quality is more important than startup size. Both voice labs accept selectable-text PDFs up to 200 MB; scanned PDFs need OCR.
