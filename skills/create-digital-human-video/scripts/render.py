#!/usr/bin/env python3
"""Submit a talking-head job to a Duix-compatible gateway and fetch its result."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

try:
    import httpx
except ImportError as exc:
    raise SystemExit("httpx is required: python3 -m pip install httpx") from exc


FAILED_STATES = {"error", "failed", "failure", "cancelled", "canceled"}
MEDIA_TYPES = {
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def string_values(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from string_values(child)
    elif isinstance(value, list):
        for child in value:
            yield from string_values(child)


def has_failed(value) -> bool:
    return any(item.strip().lower() in FAILED_STATES for item in string_values(value))


def request_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"} if token else {}


def media_type(path: Path) -> str:
    try:
        return MEDIA_TYPES[path.suffix.lower()]
    except KeyError as exc:
        allowed = ", ".join(sorted(MEDIA_TYPES))
        raise SystemExit(f"unsupported media extension for {path}; allowed: {allowed}") from exc


def post_job(client, args, job_id: str) -> dict:
    fields = {
        "code": job_id,
        "chaofen": str(args.chaofen),
        "watermark_switch": str(args.watermark),
        "pn": str(args.pn),
    }
    with args.video.open("rb") as video_handle:
        files = {"video": (args.video.name, video_handle, media_type(args.video))}
        if args.audio:
            endpoint = "/jobs/talking-head-from-audio"
            with args.audio.open("rb") as audio_handle:
                files["audio"] = (args.audio.name, audio_handle, media_type(args.audio))
                response = client.post(endpoint, data=fields, files=files)
        else:
            endpoint = "/jobs/talking-head-from-text"
            fields.update({"text": args.text, "lang": args.lang})
            if args.reference_text:
                fields["reference_text"] = args.reference_text
            response = client.post(endpoint, data=fields, files=files)
    response.raise_for_status()
    return response.json()


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", required=True, type=Path, help="Reference MP4 or MOV")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--text", help="Speech text")
    source.add_argument("--text-file", type=Path, help="UTF-8 speech text file")
    source.add_argument("--audio", type=Path, help="Existing WAV, MP3, or M4A speech")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--url", default=os.environ.get("DUIX_GATEWAY_URL", "http://127.0.0.1:8787"))
    parser.add_argument("--token", default=os.environ.get("DUIX_GATEWAY_TOKEN", ""))
    parser.add_argument("--lang", default="zh")
    parser.add_argument("--reference-text")
    parser.add_argument("--job-id", default=None)
    parser.add_argument("--poll-interval", type=float, default=5.0)
    parser.add_argument("--timeout", type=float, default=3600.0)
    parser.add_argument("--chaofen", type=int, choices=(0, 1), default=0)
    parser.add_argument("--watermark", type=int, choices=(0, 1), default=0)
    parser.add_argument("--pn", type=int, default=1)
    parser.add_argument("--submit-only", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    args.url = args.url.rstrip("/")
    args.video = args.video.resolve()
    if args.text_file:
        args.text_file = args.text_file.resolve()
        args.text = args.text_file.read_text(encoding="utf-8").strip()
    if args.audio:
        args.audio = args.audio.resolve()
    if not args.video.is_file() or (args.audio and not args.audio.is_file()):
        raise SystemExit("input media file does not exist")
    if not args.audio and not (args.text or "").strip():
        raise SystemExit("speech text is empty")

    output = args.output.resolve()
    manifest_path = (args.manifest or output.with_suffix(".manifest.json")).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    job_id = args.job_id or uuid.uuid4().hex
    started = datetime.now(timezone.utc)

    inputs = {"video": {"path": str(args.video), "sha256": sha256(args.video)}}
    if args.audio:
        inputs["audio"] = {"path": str(args.audio), "sha256": sha256(args.audio)}
    else:
        inputs["text_sha256"] = hashlib.sha256(args.text.encode("utf-8")).hexdigest()

    manifest = {
        "schema_version": 1,
        "provider": {"name": "duix-gateway", "url": args.url},
        "job_id": job_id,
        "started_at": started.isoformat(),
        "inputs": inputs,
        "status": "submitting",
    }

    timeout = httpx.Timeout(None, connect=20.0)
    with httpx.Client(base_url=args.url, headers=request_headers(args.token), timeout=timeout) as client:
        health = client.get("/health")
        health.raise_for_status()
        health_data = health.json()
        if not health_data.get("ready", health_data.get("status") == "ok"):
            raise SystemExit(f"gateway is not ready: {json.dumps(health_data, ensure_ascii=False)}")

        submission = post_job(client, args, job_id)
        manifest.update({"status": "submitted", "submission": submission})
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if args.submit_only:
            print(json.dumps({"job_id": job_id, "manifest": str(manifest_path)}, ensure_ascii=False))
            return 0

        deadline = time.monotonic() + args.timeout
        query = None
        while time.monotonic() < deadline:
            response = client.get(f"/jobs/{job_id}")
            response.raise_for_status()
            query = response.json()
            if has_failed(query.get("duix", query)):
                manifest.update({"status": "failed", "query": query})
                manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                raise SystemExit("backend reported a failed job")
            if query.get("result_url") or query.get("result_file"):
                break
            time.sleep(args.poll_interval)
        else:
            manifest.update({"status": "timeout", "query": query})
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            raise SystemExit(f"job timed out after {args.timeout:g} seconds")

        result_url = query.get("result_url") or f"/preview/result/{query['result_file']}"
        with client.stream("GET", result_url) as response:
            response.raise_for_status()
            with output.open("wb") as target:
                for chunk in response.iter_bytes():
                    target.write(chunk)

    manifest.update({
        "status": "validating",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "query": query,
        "output": {"path": str(output), "size": output.stat().st_size, "sha256": sha256(output)},
    })
    validator = Path(__file__).with_name("validate_output.py")
    validation_process = subprocess.run(
        [sys.executable, str(validator), str(output), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        validation = json.loads(validation_process.stdout)
    except json.JSONDecodeError:
        validation = {
            "valid": False,
            "errors": [validation_process.stderr.strip() or "validator returned invalid JSON"],
        }
    manifest["validation"] = validation
    manifest["status"] = "completed" if validation_process.returncode == 0 else "validation_failed"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if validation_process.returncode:
        print(json.dumps({"job_id": job_id, "manifest": str(manifest_path), "validation": validation}, ensure_ascii=False))
        return 1
    print(json.dumps({"job_id": job_id, "output": str(output), "manifest": str(manifest_path)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
