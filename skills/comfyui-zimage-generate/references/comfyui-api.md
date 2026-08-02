# ComfyUI API notes

ComfyUI API workflow files are JSON objects keyed by node ID. Each node usually has:

```json
{
  "6": {
    "class_type": "CLIPTextEncode",
    "inputs": {
      "text": "prompt text"
    }
  }
}
```

The runner patches inputs with `NODE_ID.INPUT=VALUE`.

## Bundled Z-Image Turbo workflow

`assets/image_z_image_turbo.json` is an API-format workflow with these notable nodes:

| Purpose | Node input |
| --- | --- |
| Positive prompt | `57:27.text` |
| Width | `57:13.width` |
| Height | `57:13.height` |
| Seed | `57:3.seed` |
| Steps | `57:3.steps` |
| CFG | `57:3.cfg` |
| Output filename prefix | `9.filename_prefix` |

The runner exposes these as `--prompt`, `--width`, `--height`, `--seed`, `--steps`, `--cfg`, and `--prefix`.

Common endpoints:

- `POST /prompt`: submit `{ "prompt": workflow, "client_id": uuid }`.
- `GET /history/{prompt_id}`: returns job history after completion.
- `GET /view?filename=...&subfolder=...&type=...`: downloads generated files.

Image outputs are normally found under:

```json
history[prompt_id]["outputs"][node_id]["images"]
```

Each image item usually contains `filename`, `subfolder`, and `type`.
