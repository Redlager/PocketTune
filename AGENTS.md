# PocketTune agent instructions

## Efficient context

- Start with this file. Read `README.md` for user-facing setup and workflow details only when relevant.
- For a phone optimization or rollback task, also read `agent/SYSTEM_PROMPT.md` and `agent/SKILL.md`.
- Inspect only files directly related to the request. Use targeted symbol searches before opening additional files; do not read the entire repository by default.
- For package preset changes, read `presets/safe_debloat.json` and the relevant validation/guard code in `core/debloater.py`.
- Keep changes focused, preserve existing behavior, and do not add dependencies without need.

## Project map

- `pocket_tune.py` — interactive CLI, explicit confirmation flow, two-phase orchestration, optional package removal, and rollback.
- `core/env_check.py` — ADB availability and authorized-device selection.
- `core/device.py` — device properties, RAM, active packages, and animation-scale collection.
- `core/debloater.py` — preset validation/matching, protected-package guard, package backup, uninstall, and restore.
- `core/tweaker.py` — setting and restoring global animation scales.
- `core/optimizer.py` — Phase 1 command sequence, settings/Doze baseline capture and restore, and Phase 2 visual choices.
- `core/benchmark.py` — PRE/POST JSON snapshots, metric interpretation, and Markdown report; creates `snapshots/` at runtime.
- `presets/safe_debloat.json` — package IDs and `safe`/`caution` risk labels.
- `CONTRIBUTING.md` — evidence and safety requirements for package-list contributions.

## Runtime and validation

- Python 3.10+; implementation uses the standard library. Android SDK Platform-Tools (`adb`) is needed to operate a device.
- Syntax check: `python -m compileall -q pocket_tune.py core tests`.
- Unit tests: `python -m unittest discover -s tests -v`. ADB-dependent operations are mocked; tests must not modify a connected device.
- Do not run `pocket_tune.py` or ADB commands that change device state without explicit user authorization. Phase 1 includes broad cache trimming; app compilation and cache trimming cannot be fully undone. Never assume a connected device is disposable.
- Run Phase 1 before Phase 2 only after the user explicitly approves the complete plan. Never answer CLI prompts on the user's behalf.
- Preset `safe` is not a universal safety guarantee. Keep `caution` entries out of automatic removal and preserve the hardcoded protected-package checks.
- Do not commit generated snapshots, device identifiers, or local ADB data.
