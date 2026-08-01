# VirtualMan Digital-Human Video Workflow

Use this extension when the user wants to create, render, validate, or troubleshoot
authorized digital-human talking-head videos with VirtualMan.

The bundled Agent Skill source is available in this extension under `skill/`.
Before taking action, read:

1. `skill/SKILL.md`
2. `skill/references/provider.md` when configuring or deploying a backend
3. `skill/references/quality-gates.md` when changing validation thresholds
4. `skill/references/safety.md` when consent, licensing, or disclosure is unclear

Follow the same safety and operational rules as the bundled skill:

- Confirm the user has rights and consent to use the supplied face, voice,
  script, and media.
- Preserve original media and write generated files to a separate output
  directory.
- Never include tokens in command output, manifests, logs, or URLs.
- Detect occupied ports before starting a local backend. Do not interrupt an
  existing process or silently change client and server ports independently.
- Poll provider jobs until a result is available, then validate the downloaded
  output before reporting completion.
