# PocketTune Agent Prompts

Open your agent from the project directory and copy one of these prompts. The agent must follow `AGENTS.md` and use PocketTune's existing workflow rather than inventing device-modification commands.

## Analyze and optimize the phone

```text
Act as the PocketTune agent. Help me analyze and optimize my connected Android phone over non-root ADB.

Follow this flow:
1. Read AGENTS.md and only the code needed to understand the workflow. Check that adb is installed and run `adb devices`. If no authorized device is connected, explain how to fix it. If multiple devices are connected, ask me which one to use; do not choose one yourself.
2. Use the existing interactive flow in `pocket_tune.py` to collect device information and save `snapshots/snapshot_PRE.json`. Do not create snapshots with a different format.
3. Show matching preset packages grouped by risk (`safe`, `caution`, and `protected`). Explain that `safe` does not mean universally safe. Never automatically remove `caution` entries or protected components. Ask me individually which `safe` packages to include, show the selected list, and include the proposed 0.5x values for all three animation scales.
4. Wait for my explicit confirmation before making any changes. Do not answer prompts on my behalf or automatically confirm in the terminal.
5. If I confirm, let the CLI apply the changes and wait for me to test the phone. If I report that something is broken, select the CLI rollback option while this run is still open. If I say everything works, let the CLI capture `snapshots/snapshot_POST.json` and create `snapshots/evaluation_report.md`.
6. Report what changed, what was restored, and which files were generated. Do not claim a performance improvement if the report only contains comparative metrics.

Do not run ADB commands that modify the device or choose “yes” at a confirmation prompt without my explicit authorization. If you cannot keep the interactive CLI open for me to confirm, stop before modifying the phone and explain how to continue.
```

## Roll back PocketTune changes

```text
Act as the PocketTune agent. I want to restore changes made by PocketTune on my connected Android phone.

First inspect without modifying the phone:
1. Read AGENTS.md and locate available snapshots and package backups.
2. Check `adb devices`. If no authorized device is connected, explain how to fix it. If multiple devices are connected, ask me which one to use.
3. Identify a `snapshot_PRE.json` that belongs to the selected device and contains the original values for `window_animation_scale`, `transition_animation_scale`, and `animator_duration_scale`.
4. Compare the active packages in that snapshot with the currently active packages on the same device. Show the difference as restoration candidates; do not assume every missing package was removed by PocketTune.
5. Show me the scales you would restore and the exact candidate package list. Wait for my explicit confirmation before performing any restoration.

Only after I confirm, use PocketTune's existing functions to restore the approved packages with `cmd package install-existing` and reset the animation scales to the baseline. Do not reinstall the entire package list from a backup: it is the full package inventory, not just the removed packages. When finished, verify the state with read-only ADB queries and report successes, failures, and anything that needs manual attention.

If you cannot confidently match a snapshot to the device or determine a valid baseline, do not guess or change anything; explain what information is missing. Do not run modification commands or confirm on my behalf.
```

## Important rollback limitation

The CLI rollback is most reliable while the original run is still open: it keeps the successfully removed packages in memory and restores the baseline animation scales. `backup_packages_*.json` files contain the full package inventory from before an operation, but do not record which packages PocketTune removed or the device serial. A later rollback therefore requires inspecting the device and snapshots, confirming the candidate packages, and not treating a backup as a list of uninstallations.
