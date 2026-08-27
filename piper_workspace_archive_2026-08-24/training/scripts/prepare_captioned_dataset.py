#!/usr/bin/env python3
"""Create a Piper dataset from timestamped YouTube JSON3 captions."""

import argparse
import json
import re
import subprocess
from pathlib import Path


def caption_events(path: Path, source_duration: float):
    data = json.loads(path.read_text(encoding="utf-8"))
    events = []
    for event in data.get("events", []):
        if event.get("aAppend") or not event.get("segs"):
            continue
        text = "".join(seg.get("utf8", "") for seg in event["segs"])
        text = re.sub(r"\s+", " ", text).strip()
        if not text or text.startswith("[") and text.endswith("]"):
            continue
        start = event.get("tStartMs", 0) / 1000
        events.append((start, text))

    # JSON3 captions are rolling windows: their declared durations overlap
    # the next event. Use the next event's start to make clips non-overlapping.
    for index, (start, text) in enumerate(events):
        if index + 1 < len(events):
            end = events[index + 1][0]
        else:
            end = source_duration
        end = min(end, source_duration)
        if 0.6 <= end - start <= 15:
            yield start, end, text


def grouped_events(path: Path, source_duration: float):
    current = None
    for start, end, text in caption_events(path, source_duration):
        if current is None:
            current = [start, end, text]
        elif (end - current[0] > 10) or current[2].rstrip().endswith((".", "?", "!")):
            yield tuple(current)
            current = [start, end, text]
        else:
            current[1] = end
            current[2] = f"{current[2]} {text}"
    if current is not None:
        yield tuple(current)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--captions", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    if args.output.exists():
        raise SystemExit(f"Refusing to overwrite existing directory: {args.output}")
    (args.output / "wavs").mkdir(parents=True)
    rows = []
    source_duration = float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(args.audio)],
            text=True,
        )
    )
    for index, (start, end, text) in enumerate(
        grouped_events(args.captions, source_duration), 1
    ):
        filename = f"clip_{index:05d}.wav"
        output = args.output / "wavs" / filename
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-ss", f"{start:.3f}", "-to", f"{end:.3f}", "-i", str(args.audio),
                "-vn", "-ac", "1", "-ar", "22050", "-c:a", "pcm_s16le", str(output),
            ],
            check=True,
        )
        rows.append(f"wavs/{filename}|{text}")

    (args.output / "metadata.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (args.output / "transcript.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (args.output / "README.md").write_text(
        "# Piper candidate dataset\n\n"
        "Audio: mono, 22050 Hz, signed 16-bit PCM WAV.\n"
        "Captions are machine-generated and must be manually reviewed before training.\n"
        "Confirm permission from the narrator/rightsholder before distributing a voice model.\n",
        encoding="utf-8",
    )
    print(f"created {len(rows)} clips in {args.output}")


if __name__ == "__main__":
    main()
