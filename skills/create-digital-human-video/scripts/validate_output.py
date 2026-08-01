#!/usr/bin/env python3
"""Validate that a media file is parseable, has A/V streams, and fully decodes."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path


def run(command):
    return subprocess.run(command, capture_output=True, text=True, check=False)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("media", type=Path)
    parser.add_argument("--max-duration", type=float, default=3600.0)
    parser.add_argument("--json", action="store_true", dest="as_json")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    path = args.media.resolve()
    errors = []
    if not path.is_file():
        errors.append("media file does not exist")
    if not shutil.which("ffprobe") or not shutil.which("ffmpeg"):
        errors.append("ffmpeg and ffprobe are required")

    report = {"path": str(path), "valid": False, "errors": errors}
    if not errors:
        probe = run([
            "ffprobe", "-v", "error", "-show_streams", "-show_format",
            "-of", "json", str(path),
        ])
        if probe.returncode:
            errors.append(probe.stderr.strip() or "ffprobe failed")
        else:
            metadata = json.loads(probe.stdout)
            streams = metadata.get("streams", [])
            duration = float(metadata.get("format", {}).get("duration") or 0)
            if not any(stream.get("codec_type") == "video" for stream in streams):
                errors.append("video stream is missing")
            if not any(stream.get("codec_type") == "audio" for stream in streams):
                errors.append("audio stream is missing")
            if duration <= 0:
                errors.append("duration is not positive")
            if duration > args.max_duration:
                errors.append(f"duration exceeds {args.max_duration:g} seconds")
            decode = run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"])
            if decode.returncode:
                errors.append(decode.stderr.strip() or "ffmpeg decode failed")
            report.update({
                "size": path.stat().st_size,
                "sha256": sha256(path),
                "duration": duration,
                "video_streams": sum(stream.get("codec_type") == "video" for stream in streams),
                "audio_streams": sum(stream.get("codec_type") == "audio" for stream in streams),
            })

    report["valid"] = not errors
    output = json.dumps(report, ensure_ascii=False, indent=2)
    print(output)
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
