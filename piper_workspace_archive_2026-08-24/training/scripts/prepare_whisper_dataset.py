#!/usr/bin/env python3
"""Build non-overlapping Piper clips from Whisper word timestamps."""

import argparse
import json
import subprocess
from pathlib import Path


def utterances(data, source_duration):
    words = []
    for segment in data.get("segments", []):
        for word in segment.get("words", []):
            text = word.get("word", "").strip()
            if text and word.get("start") is not None and word.get("end") is not None:
                words.append((float(word["start"]), float(word["end"]), text))

    current = []
    for word in words:
        current.append(word)
        duration = word[1] - current[0][0]
        if word[2][-1:] in ".!?" or duration >= 8:
            yield current[0][0], min(word[1], source_duration), " ".join(w[2] for w in current)
            current = []
    if current:
        yield current[0][0], min(current[-1][1], source_duration), " ".join(w[2] for w in current)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--audio", type=Path, required=True)
    p.add_argument("--whisper-json", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    if args.output.exists():
        raise SystemExit(f"Refusing to overwrite existing directory: {args.output}")
    args.output.joinpath("wavs").mkdir(parents=True)
    duration = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(args.audio)], text=True))
    rows = []
    data = json.loads(args.whisper_json.read_text(encoding="utf-8"))
    for index, (start, end, text) in enumerate(utterances(data, duration), 1):
        if end - start < 0.6:
            continue
        name = f"clip_{index:05d}.wav"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{start:.3f}", "-to", f"{end:.3f}", "-i", str(args.audio), "-vn", "-ac", "1", "-ar", "22050", "-c:a", "pcm_s16le", str(args.output / "wavs" / name)], check=True)
        rows.append(f"wavs/{name}|{text}")
    for filename in ("metadata.csv", "transcript.txt"):
        args.output.joinpath(filename).write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"created {len(rows)} clips in {args.output}")


if __name__ == "__main__":
    main()
