---
name: pockettune-maintenance
description: Maintain, debug, modify, or validate the PocketTune Python CLI and its Android ADB workflows.
---

# PocketTune maintenance

Use this skill for PocketTune-specific bug fixes, code changes, preset updates, and validation.

## Workflow

1. Read the repository `AGENTS.md` first and identify the user-visible behavior requested.
2. Locate the relevant symbol or package with a targeted search. Open only the affected module, its direct callers/dependencies, and related documentation or tests.
3. Trace any device-changing path before editing. Make the smallest change that preserves the confirmation, safety, and rollback behavior.
4. Validate the exact change. At minimum, run `python -m compileall -q pocket_tune.py core` for Python changes. For preset edits, parse the JSON and verify each record has a valid package ID, name, and supported risk value using the existing validation in `core/debloater.py`.
5. Report changed files, validation performed, and any remaining risk or limitation.

## Device safety

- Never run the interactive CLI or device-mutating ADB commands against a connected phone without explicit user authorization.
- Treat package removal and animation changes as stateful operations. Preserve confirmation gates, backups, protected-package checks, and rollback paths.
- Do not describe a package as universally safe; device, region, carrier, and firmware can change its behavior.

Refer to `AGENTS.md` for the project map, general context-loading guidance, and repository conventions; do not duplicate that reference material here.
