#!/usr/bin/env python3
"""Fail before deployment when a configured host port is already occupied."""

import os
import socket
import sys
from pathlib import Path


def load_env(path: Path) -> None:
    if not path.is_file():
        raise SystemExit(f"missing {path}; copy .env.example to .env and set a strong token")
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def available(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("0.0.0.0", port))
        except OSError:
            return False
    return True


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    load_env(root / ".env")
    ports = {
        "gateway": int(os.environ.get("GATEWAY_PORT", "8787")),
        "tts": int(os.environ.get("TTS_HOST_PORT", "18180")),
        "asr": int(os.environ.get("ASR_HOST_PORT", "10095")),
        "face-to-face": int(os.environ.get("F2F_HOST_PORT", "8383")),
    }
    conflicts = [f"{name}={port}" for name, port in ports.items() if not available(port)]
    if conflicts:
        print("configured ports are occupied: " + ", ".join(conflicts), file=sys.stderr)
        print("change the corresponding values in .env; no process was interrupted", file=sys.stderr)
        return 1
    print("ports available: " + ", ".join(f"{name}={port}" for name, port in ports.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
