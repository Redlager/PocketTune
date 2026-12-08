---
name: pockettune-maintenance
description: Maintain, debug, and validate PocketTune's Python CLI and two-phase ADB workflow.
---

# PocketTune maintenance skill

Use for PocketTune-specific code changes, debugging, and validation. This skill complements `AGENTS.md` and `agent/SYSTEM_PROMPT.md`; read them first rather than duplicating their full guidance.

## Workflow

1. Understand the request and identify only the directly affected modules.
2. Trace the relevant code path through `pocket_tune.py`, `core/optimizer.py`, and its direct dependencies. Preserve explicit approval, package guards, baseline capture, and rollback reporting.
3. Make the smallest change that satisfies the request. Keep ADB-dependent unit tests mocked; never connect to or modify a phone for validation.
4. Run `python -m unittest discover -s tests -v` and `python -m compileall -q pocket_tune.py core tests`.
5. Report changed files, validation results, and remaining limitations, especially when an operation cannot be reversed.

## Phase 1/Phase 2 invariants

- Phase 1 commands must remain sequential and stop at the first failure.
- The complete Phase 1 plan requires explicit user approval before any device writes.
- Phase 2 applies only the visual option the user selects.
- Cache trimming and ART compilation are not fully reversible; never report their rollback as complete.
