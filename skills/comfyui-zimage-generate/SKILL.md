---
name: comfyui-zimage-generate
description: Submit and monitor remote ComfyUI API workflows for Z-Image or other image generation jobs, including Basic Auth, custom HTTPS endpoints, prompt JSON patching, history polling, and downloading generated images. Use when the user asks Codex to run a ComfyUI workflow_api.json, generate images with Z-Image through ComfyUI, or package a reusable ComfyUI image-generation workflow.
---

# ComfyUI Z-Image Generate

Use this skill to submit a ComfyUI API workflow JSON to a local or remote ComfyUI server, wait for completion, and download generated image files.

## Environment

Read credentials from environment variables. Never write secrets into the repository.

```bash
export COMFY_BASE_URL="http://127.0.0.1:8188"
export COMFY_USER="admin"
export COMFY_PASSWORD="..."
export COMFY_VERIFY_TLS="false"
```

The runner also auto-loads `~/.codex/comfyui.env` when present. Existing process environment variables take precedence. Set `COMFY_ENV_FILE=/path/to/file` to use a different env file.

`COMFY_VERIFY_TLS=false` is harmless for HTTP and matches a server using a temporary or self-signed HTTPS certificate. Use `true` after a valid HTTPS certificate is installed.

## Quick start

Run the bundled script:

```bash
python3 skills/comfyui-zimage-generate/scripts/run_workflow.py \
  --prompt "a refined product icon for VirtualMan" \
  --width 1024 \
  --height 1024 \
  --out-dir output/comfyui-zimage
```

The script:

1. Loads the bundled Z-Image Turbo workflow by default.
2. Optionally patches node input values.
3. POSTs the workflow to `/prompt`.
4. Polls `/history/{prompt_id}`.
5. Downloads image outputs from `/view`.
6. Writes `history.json` and `manifest.json` beside the downloaded files.

To run a custom ComfyUI API workflow, pass `--workflow workflow_api.json`.

## Bundled Z-Image Turbo workflow

The bundled workflow is `assets/image_z_image_turbo.json`.

Use these convenience flags for the bundled workflow:

```bash
python3 skills/comfyui-zimage-generate/scripts/run_workflow.py \
  --prompt "Latina female with thick wavy hair, harbor boats behind" \
  --width 1024 \
  --height 1024 \
  --seed 872435392080833 \
  --steps 20 \
  --cfg 1 \
  --prefix z-image-turbo \
  --out-dir output/comfyui-zimage
```

Convenience flag mapping:

- `--prompt` -> `57:27.text`
- `--width` -> `57:13.width`
- `--height` -> `57:13.height`
- `--seed` -> `57:3.seed`
- `--steps` -> `57:3.steps`
- `--cfg` -> `57:3.cfg`
- `--prefix` -> `9.filename_prefix`

## Patching workflow inputs

Use `--set NODE_ID.INPUT=VALUE` to patch ComfyUI API workflow node inputs before submission.

Examples:

```bash
python3 skills/comfyui-zimage-generate/scripts/run_workflow.py \
  --workflow workflow_api.json \
  --set 6.text="a refined product icon for VirtualMan" \
  --set 25.width=1024 \
  --set 25.height=1024 \
  --out-dir output/comfyui-zimage
```

Values are parsed as JSON when possible, so `1024`, `true`, `false`, arrays, and objects keep their types. Otherwise the value is treated as a string.

## Safety and operating notes

- Check port conflicts before starting any local ComfyUI instance. This skill does not start or stop servers.
- Do not print `COMFY_PASSWORD` or embed it in shell commands.
- Prefer ComfyUI API-format workflows, usually exported as `workflow_api.json`, not UI-only workflow JSON.
- If the server uses Basic Auth, both `COMFY_USER` and `COMFY_PASSWORD` must be set.
- If the server is remote, keep generated media out of Git unless the project explicitly needs those assets.

## Resources

- `scripts/run_workflow.py`: deterministic runner for submit, poll, download, and manifest.
- `assets/image_z_image_turbo.json`: bundled ComfyUI API workflow for Z-Image Turbo text-to-image.
- `references/comfyui-api.md`: API endpoint and workflow patching notes.
