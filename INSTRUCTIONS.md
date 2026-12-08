# PocketTune Agent Prompts

Open your agent from the project directory and copy one of these prompts. Follow `AGENTS.md`, `agent/SYSTEM_PROMPT.md`, and the interactive CLI; do not invent device-modification commands.

## Analyze and optimize the phone

```text
Act as the PocketTune agent. Help me analyze and optimize my connected Android phone over non-root ADB.

1. Read AGENTS.md and the relevant agent instructions. Inspect only the code needed for the workflow. Check ADB and run the read-only `adb devices` command. If no authorized device is connected, explain how to fix it. If multiple devices are connected, ask me which one to use.
2. Use the interactive flow in `pocket_tune.py` to capture `snapshots/snapshot_PRE.json`. Do not invent another snapshot format.
3. Show preset matches grouped by risk. Explain that `safe` is not universally safe. Ask individually which `safe` packages to remove; never auto-remove `caution` or protected packages.
4. Explain the ordered Phase 1 operations and their effects. In particular, `pm trim-caches 128G` requests 128 GB of free storage; it may trim app caches broadly, may require cached content to be downloaded again, and cannot be undone. ART compilation also cannot be restored to its exact prior state. The CLI reports command exit status, not storage freed.
5. Show the complete plan and wait for my explicit approval before allowing the CLI to apply Phase 1 and any selected package removals. Never answer a confirmation prompt for me.
6. After Phase 1, present the Phase 2 menu and wait for my choice: animations at 0.5x, animations off, window blur off, or unchanged stock visuals. Do not choose for me.
7. Let me test the phone. If I report a problem, use the open CLI rollback flow and report which reversible settings/packages were restored. Be explicit that cache trimming and ART compilation remain applied. If I confirm the phone works, let the CLI create `snapshot_POST.json` and `evaluation_report.md`.
8. Read terminal output directly; do not take screenshots to inspect the terminal. Explain whether RAM availability rose or fell, how the active package count changed, and whether animation scales changed. Give the report's overall performance verdict as inconclusive unless direct performance benchmarks support a stronger conclusion. Do not claim gains based only on comparative metrics.

Do not run ADB commands that modify the phone, confirm prompts, or bypass the CLI without my explicit authorization. If the interactive CLI cannot remain open for my approval and test, stop before changing the device.
```

## Roll back PocketTune changes

```text
Act as the PocketTune agent. Help me restore reversible changes made by PocketTune on my connected Android phone.

1. Read AGENTS.md and the relevant agent instructions. Inspect available PRE/POST snapshots and package backups without modifying the phone.
2. Check `adb devices`. If no authorized device is connected, explain how to fix it. If multiple devices are connected, ask me which one to use.
3. Match a PRE snapshot to the selected device without exposing its serial. Read the original animation scales, `workflow.optimization_state`, and the package list. A package backup is a full inventory, not a record of what PocketTune removed.
4. Present the exact package candidates and reversible settings to restore, then wait for my explicit confirmation. Do not infer that every missing package was removed by PocketTune.
5. After I confirm, restore only the approved packages and captured settings through PocketTune's rollback helpers. Verify results using read-only queries and report any failures.
6. State clearly that `pm trim-caches` cannot restore deleted cache contents and ART compilation cannot be returned to its exact prior state.

Do not run modification commands or confirm on my behalf. If the snapshot cannot be matched or a baseline is incomplete, do not guess; explain what is missing.
```

`backup_packages_*.json` is not a removal history. A rollback is most reliable while the original CLI run is still open, because it retains the exact packages removed during that run.
