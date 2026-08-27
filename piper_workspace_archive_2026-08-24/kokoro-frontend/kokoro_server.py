#!/usr/bin/env python3
"""Tiny local Kokoro web app. One model, all bundled voice embeddings."""

import argparse
import io
import json
import re
import threading
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import soundfile as sf
from kokoro_onnx import Kokoro
from pypdf import PdfReader


WEB = Path(__file__).resolve().parent
MODEL = WEB / "kokoro_models" / "kokoro-v1.0.int8.onnx"
VOICES = WEB / "kokoro_models" / "voices-v1.0.bin"
LANGUAGES = {
    "af": "en-us", "am": "en-us", "bf": "en-gb", "bm": "en-gb",
    "ef": "es", "em": "es", "ff": "fr-fr", "hf": "hi", "hm": "hi",
    "if": "it", "im": "it", "jf": "ja", "jm": "ja", "pf": "pt-br",
    "pm": "pt-br", "zf": "cmn", "zm": "cmn",
}


class App:
    def __init__(self):
        self.tts = None
        self.lock = threading.Lock()

    def engine(self):
        if self.tts is None:
            if not MODEL.is_file() or not VOICES.is_file():
                raise RuntimeError("Kokoro model files are missing; see kokoro_README.md")
            self.tts = Kokoro(str(MODEL), str(VOICES))
        return self.tts

    def voices(self):
        if not VOICES.is_file():
            return []
        import numpy as np
        with np.load(VOICES) as data:
            return sorted(str(name) for name in data.files)

    def synthesize(self, payload):
        text = str(payload.get("text", "")).strip()
        voice = str(payload.get("voice", ""))
        if not text or len(text) > 12000:
            raise ValueError("Text must contain 1–12,000 characters")
        if voice not in self.voices():
            raise ValueError("Choose a valid Kokoro voice")
        speed = max(0.6, min(1.4, float(payload.get("speed", 1.0))))
        expression = max(0.0, min(1.0, float(payload.get("expressiveness", 0.5))))
        sentence_pause = max(0.0, min(0.8, float(payload.get("sentence_pause", 0.25))))
        sentence_pause += expression * 0.12
        clause_pause = 0.06 + expression * 0.10
        with self.lock:
            samples, rate = self.engine().create(
                text, voice=voice, speed=speed, lang=LANGUAGES.get(voice[:2], "en-us"),
                sentence_pause=sentence_pause, clause_pause=clause_pause
            )
        output = io.BytesIO()
        sf.write(output, samples, rate, format="WAV", subtype="PCM_16")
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
            self.send_json(APP.voices())
            return
        if path == "/":
            path = "/kokoro.html"
        file_path = (WEB / path.lstrip("/")).resolve()
        if WEB not in file_path.parents or not file_path.is_file():
            self.send_error(404)
            return
        body = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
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
            APP.tts = None if isinstance(exc, RuntimeError) else APP.tts
            self.send_json({"error": str(exc)}, 400)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    print(f"Found {len(APP.voices())} Kokoro voice(s)")
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
