#!/usr/bin/env python3
"""Tiny local Piper web app. Keeps discovered voices loaded for fast synthesis."""

import argparse
import io
import json
import re
import mimetypes
import threading
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from pypdf import PdfReader
from piper.voice import PiperVoice, SynthesisConfig


WEB = Path(__file__).resolve().parent
DEFAULT_VOICE_DIRS = [WEB / "prebuilt_voices", WEB / "voice_runs"]


def discover_voices():
    voices = {}
    for directory in DEFAULT_VOICE_DIRS:
        if not directory.exists():
            continue
        for model in sorted(directory.rglob("*.onnx")):
            config = model.with_name(model.name + ".json")
            if config.exists():
                voices[str(model)] = {
                    "id": str(model),
                    "name": model.stem.replace("_", " "),
                    "model": model,
                    "config": config,
                }
    return voices


class App:
    def __init__(self):
        self.voices = discover_voices()
        self.loaded = {}
        self.lock = threading.Lock()

    def voice(self, model_id):
        if model_id not in self.voices:
            raise ValueError("Unknown voice")
        with self.lock:
            if model_id not in self.loaded:
                item = self.voices[model_id]
                self.loaded[model_id] = PiperVoice.load(item["model"], config_path=item["config"])
            return self.loaded[model_id]

    def synthesize(self, payload):
        text = str(payload.get("text", "")).strip()
        model_id = payload.get("voice")
        if not text or len(text) > 12000:
            raise ValueError("Text must contain 1–12,000 characters")
        if not model_id:
            raise ValueError("Choose a voice")

        voice = self.voice(model_id)
        options = SynthesisConfig(
            length_scale=float(payload.get("length_scale", 1.0)),
            noise_scale=float(payload.get("noise_scale", 0.667)),
            noise_w_scale=float(payload.get("noise_w_scale", 0.8)),
        )
        output = io.BytesIO()
        with wave.open(output, "wb") as wav:
            first = True
            for chunk in voice.synthesize(text, options):
                if first:
                    wav.setnchannels(chunk.sample_channels)
                    wav.setsampwidth(chunk.sample_width)
                    wav.setframerate(chunk.sample_rate)
                    first = False
                wav.writeframes(chunk.audio_int16_bytes)
        return output.getvalue()

    def synthesize_chapter(self, payload):
        text = str(payload.get("text", "")).strip()
        if not text or len(text) > 1_000_000:
            raise ValueError("Chapter must contain 1–1,000,000 characters")
        parts, current = [], ""
        for sentence in re.split(r"(?<=[.!?…])\s+", text):
            if current and len(current) + len(sentence) + 1 > 11000:
                parts.append(current)
                current = ""
            current = f"{current} {sentence}".strip()
        if current:
            parts.append(current)
        audio = [self.synthesize({**payload, "text": part}) for part in parts]
        output = io.BytesIO()
        with wave.open(io.BytesIO(audio[0]), "rb") as first, wave.open(output, "wb") as wav:
            wav.setnchannels(first.getnchannels())
            wav.setsampwidth(first.getsampwidth())
            wav.setframerate(first.getframerate())
            wav.writeframes(first.readframes(first.getnframes()))
            for raw in audio[1:]:
                with wave.open(io.BytesIO(raw), "rb") as part:
                    wav.writeframes(part.readframes(part.getnframes()))
        return output.getvalue()

    @staticmethod
    def extract_pdf(raw_pdf):
        if len(raw_pdf) > 200 * 1024 * 1024:
            raise ValueError("PDF is larger than the 200 MB limit")
        reader = PdfReader(io.BytesIO(raw_pdf))
        pages = [(page.extract_text() or "").strip() for page in reader.pages]
        text = "\n\n".join(page for page in pages if page)
        if not text.strip():
            raise ValueError("No selectable text found; scanned PDFs need OCR")
        chapter_pattern = re.compile(r"^\s*((?:chapter|part)\s+(?:[0-9]+|[ivxlcdm]+)(?:\s*[:.\-]\s*.*)?)\s*$", re.I)
        chapters, current_title, current_lines = [], "Document", []
        for page in pages:
            for line in page.splitlines():
                match = chapter_pattern.match(line)
                if match and current_lines:
                    chapters.append({"title": current_title, "text": "\n".join(current_lines).strip()})
                    current_title, current_lines = match.group(1).strip(), []
                elif match:
                    current_title = match.group(1).strip()
                elif line.strip():
                    current_lines.append(line.strip())
        if current_lines:
            chapters.append({"title": current_title, "text": "\n".join(current_lines).strip()})
        return {"text": text[:1_000_000], "chapters": chapters or [{"title": "Document", "text": text[:1_000_000]}]}


APP = App()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(fmt % args)

    def send_json(self, value, status=200):
        body = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/voices":
            self.send_json([
                {"id": item["id"], "name": item["name"]}
                for item in APP.voices.values()
            ])
            return
        if path == "/":
            path = "/index.html"
        file_path = (WEB / path.lstrip("/")).resolve()
        if WEB not in file_path.parents or not file_path.is_file():
            self.send_error(404)
            return
        body = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(file_path.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        path = urlparse(self.path).path
        if path not in ("/api/synthesize", "/api/extract-pdf"):
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(size)
            if path == "/api/extract-pdf":
                self.send_json(APP.extract_pdf(raw))
                return
            payload = json.loads(raw)
            audio = APP.synthesize_chapter(payload) if payload.get("chapter") else APP.synthesize(payload)
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(audio)))
            self.end_headers()
            self.wfile.write(audio)
        except Exception as exc:
            self.send_json({"error": str(exc)}, 400)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    print(f"Loaded {len(APP.voices)} voice(s)")
    for item in APP.voices.values():
        print(f"- {item['name']}: {item['model']}")
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
