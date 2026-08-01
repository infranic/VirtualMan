# Quality gates

Require all of the following before reporting a completed render:

- FFprobe can parse the output container.
- At least one video stream and one audio stream exist.
- Duration is positive and does not exceed the requested operational limit.
- FFmpeg can decode the full file without an error.
- The file is not empty and its SHA-256 hash is recorded in the manifest.

The bundled validator checks container integrity, streams, duration, and full
decode. Visual lip-sync, identity fidelity, subtitle safe areas, and unnatural
motion still require review or a separately configured model-based evaluator.
Do not claim that technical container validation proves visual quality.
