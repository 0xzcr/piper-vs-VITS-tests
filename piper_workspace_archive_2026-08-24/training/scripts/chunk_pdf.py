#!/usr/bin/env python3
"""Extract a PDF into bounded text chunks suitable for Piper sentence synthesis."""

import argparse
import re
from pathlib import Path

from pypdf import PdfReader


def chunks(pdf: Path, target: int = 1200, maximum: int = 1600):
    carry = ""
    for page in PdfReader(str(pdf)).pages:
        text = re.sub(r"\s+", " ", page.extract_text() or "").strip()
        if not text:
            continue
        carry = f"{carry} {text}".strip()
        while len(carry) >= target:
            cut = carry.rfind(" ", 0, maximum + 1)
            if cut < target:
                cut = target
            yield carry[:cut].strip()
            carry = carry[cut:].lstrip()
    if carry:
        yield carry


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = list(chunks(args.pdf))
    args.output.write_text("\n\n".join(result) + "\n", encoding="utf-8")
    print(f"wrote {len(result)} chunks to {args.output}")


if __name__ == "__main__":
    main()
