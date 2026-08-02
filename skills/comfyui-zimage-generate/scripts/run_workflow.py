#!/usr/bin/env python3
"""Submit a ComfyUI API workflow, poll history, and download image outputs."""

from __future__ import annotations

import argparse
import base64
import json
import os
import ssl
import sys
import time
import uuid
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


DEFAULT_BASE_URL = "http://127.0.0.1:8188"
DEFAULT_ENV_FILE = Path("~/.codex/comfyui.env").expanduser()
SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_WORKFLOW = SCRIPT_DIR.parent / "assets" / "image_z_image_turbo.json"
Z_IMAGE_TURBO_PATCHES = {
    "prompt": "57:27.text",
    "width": "57:13.width",
    "height": "57:13.height",
    "seed": "57:3.seed",
    "steps": "57:3.steps",
    "cfg": "57:3.cfg",
    "prefix": "9.filename_prefix",
}


def die(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def parse_bool(value: str | None, default: bool) -> bool:
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def parse_value(value: str) -> Any:
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def load_workflow(path: Path) -> dict[str, Any]:
    if not path.exists():
        die(f"workflow not found: {path}")
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        die("workflow JSON must be an object")
    return data


def apply_patch(workflow: dict[str, Any], patch: str) -> None:
    if "=" not in patch or "." not in patch.split("=", 1)[0]:
        die(f"invalid --set value: {patch!r}; expected NODE_ID.INPUT=VALUE")
    target, raw_value = patch.split("=", 1)
    node_id, input_name = target.split(".", 1)
    if node_id not in workflow:
        die(f"node id not found in workflow: {node_id}")
    node = workflow[node_id]
    if not isinstance(node, dict):
        die(f"node {node_id} is not an object")
    inputs = node.setdefault("inputs", {})
    if not isinstance(inputs, dict):
        die(f"node {node_id}.inputs is not an object")
    inputs[input_name] = parse_value(raw_value)


def apply_named_patch(workflow: dict[str, Any], name: str, value: Any) -> None:
    if value is None:
        return
    target = Z_IMAGE_TURBO_PATCHES[name]
    apply_patch(workflow, f"{target}={json.dumps(value, ensure_ascii=False)}")


def ssl_context(verify_tls: bool) -> ssl.SSLContext | None:
    if verify_tls:
        return None
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context


def auth_header(user: str | None, password: str | None) -> dict[str, str]:
    if not user and not password:
        return {}
    if not user or not password:
        die("set both COMFY_USER and COMFY_PASSWORD for Basic Auth")
    token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
    return {"Authorization": f"Basic {token}"}


def request_json(
    method: str,
    url: str,
    *,
    auth: dict[str, str],
    verify_tls: bool,
    body: dict[str, Any] | None = None,
    timeout: int = 60,
) -> Any:
    headers = {"Accept": "application/json", **auth}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = Request(url, data=data, headers=headers, method=method)
    try:
        with urlopen(request, timeout=timeout, context=ssl_context(verify_tls)) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        die(f"{method} {url} failed with HTTP {exc.code}: {detail}")
    except URLError as exc:
        die(f"{method} {url} failed: {exc.reason}")


def request_bytes(
    url: str,
    *,
    auth: dict[str, str],
    verify_tls: bool,
    timeout: int = 60,
) -> bytes:
    request = Request(url, headers=auth, method="GET")
    try:
        with urlopen(request, timeout=timeout, context=ssl_context(verify_tls)) as response:
            return response.read()
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        die(f"GET {url} failed with HTTP {exc.code}: {detail}")
    except URLError as exc:
        die(f"GET {url} failed: {exc.reason}")


def safe_filename(value: str) -> str:
    return Path(value).name.replace("/", "_").replace("\\", "_")


def collect_images(history_item: dict[str, Any]) -> list[dict[str, str]]:
    outputs = history_item.get("outputs", {})
    if not isinstance(outputs, dict):
        return []
    images: list[dict[str, str]] = []
    for node_id, output in outputs.items():
        if not isinstance(output, dict):
            continue
        for image in output.get("images", []) or []:
            if not isinstance(image, dict) or "filename" not in image:
                continue
            images.append(
                {
                    "node_id": str(node_id),
                    "filename": str(image.get("filename", "")),
                    "subfolder": str(image.get("subfolder", "")),
                    "type": str(image.get("type", "output")),
                }
            )
    return images


def build_view_url(base_url: str, image: dict[str, str]) -> str:
    query = urlencode(
        {
            "filename": image["filename"],
            "subfolder": image["subfolder"],
            "type": image["type"],
        }
    )
    return f"{base_url.rstrip('/')}/view?{query}"


def main() -> int:
    load_env_file(Path(os.environ.get("COMFY_ENV_FILE", str(DEFAULT_ENV_FILE))).expanduser())

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workflow", default=str(DEFAULT_WORKFLOW), help="ComfyUI API workflow JSON path")
    parser.add_argument("--out-dir", default="output/comfyui-zimage", help="Directory for outputs")
    parser.add_argument("--base-url", default=os.environ.get("COMFY_BASE_URL", DEFAULT_BASE_URL))
    parser.add_argument("--prompt", help="Patch bundled Z-Image Turbo positive prompt")
    parser.add_argument("--width", type=int, help="Patch bundled Z-Image Turbo width")
    parser.add_argument("--height", type=int, help="Patch bundled Z-Image Turbo height")
    parser.add_argument("--seed", type=int, help="Patch bundled Z-Image Turbo seed")
    parser.add_argument("--steps", type=int, help="Patch bundled Z-Image Turbo steps")
    parser.add_argument("--cfg", type=float, help="Patch bundled Z-Image Turbo CFG")
    parser.add_argument("--prefix", help="Patch bundled Z-Image Turbo output filename prefix")
    parser.add_argument("--set", action="append", default=[], metavar="NODE.INPUT=VALUE", help="Patch workflow node input")
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--poll-interval", type=float, default=2.0)
    parser.add_argument("--max-wait", type=float, default=900)
    parser.add_argument("--dry-run", action="store_true", help="Patch and print workflow summary without submitting")
    parser.add_argument("--verify-tls", default=os.environ.get("COMFY_VERIFY_TLS", "false"))
    args = parser.parse_args()

    workflow_path = Path(args.workflow)
    out_dir = Path(args.out_dir)
    verify_tls = parse_bool(args.verify_tls, default=False)
    workflow = load_workflow(workflow_path)
    apply_named_patch(workflow, "prompt", args.prompt)
    apply_named_patch(workflow, "width", args.width)
    apply_named_patch(workflow, "height", args.height)
    apply_named_patch(workflow, "seed", args.seed)
    apply_named_patch(workflow, "steps", args.steps)
    apply_named_patch(workflow, "cfg", args.cfg)
    apply_named_patch(workflow, "prefix", args.prefix)
    for patch in args.set:
        apply_patch(workflow, patch)

    if args.dry_run:
        named_patch_count = sum(
            value is not None
            for value in (args.prompt, args.width, args.height, args.seed, args.steps, args.cfg, args.prefix)
        )
        print(
            json.dumps(
                {
                    "base_url": args.base_url,
                    "workflow": str(workflow_path),
                    "workflow_nodes": len(workflow),
                    "patched": named_patch_count + len(args.set),
                },
                indent=2,
            )
        )
        return 0

    auth = auth_header(os.environ.get("COMFY_USER"), os.environ.get("COMFY_PASSWORD"))
    client_id = str(uuid.uuid4())
    base_url = args.base_url.rstrip("/")

    submit = request_json(
        "POST",
        f"{base_url}/prompt",
        auth=auth,
        verify_tls=verify_tls,
        timeout=args.timeout,
        body={"prompt": workflow, "client_id": client_id},
    )
    prompt_id = submit.get("prompt_id")
    if not prompt_id:
        die(f"missing prompt_id in response: {submit}")
    print(f"prompt_id: {prompt_id}")

    started = time.monotonic()
    history_item: dict[str, Any] | None = None
    while time.monotonic() - started <= args.max_wait:
        history = request_json(
            "GET",
            f"{base_url}/history/{prompt_id}",
            auth=auth,
            verify_tls=verify_tls,
            timeout=args.timeout,
        )
        if isinstance(history, dict) and prompt_id in history:
            history_item = history[prompt_id]
            break
        time.sleep(args.poll_interval)

    if history_item is None:
        die(f"timed out waiting for prompt_id {prompt_id}")

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "history.json").write_text(json.dumps(history_item, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest: dict[str, Any] = {
        "prompt_id": prompt_id,
        "client_id": client_id,
        "base_url": base_url,
        "workflow": str(workflow_path),
        "downloaded": [],
    }

    for index, image in enumerate(collect_images(history_item), start=1):
        view_url = build_view_url(base_url, image)
        payload = request_bytes(view_url, auth=auth, verify_tls=verify_tls, timeout=args.timeout)
        filename = f"{index:02d}-{image['node_id']}-{safe_filename(image['filename'])}"
        target = out_dir / filename
        target.write_bytes(payload)
        manifest["downloaded"].append({**image, "path": str(target), "bytes": len(payload)})
        print(f"wrote: {target}")

    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"manifest: {out_dir / 'manifest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
