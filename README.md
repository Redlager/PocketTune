# PocketTune

PocketTune is a non-root Android optimization CLI using the Android Debug Bridge (ADB). It includes reversible system-setting tweaks, optional package removal, and Phase 1 operations that cannot be fully undone.

> **Use at your own risk.** A package marked `safe` is only a candidate, not a guarantee for every device, region, Android version, or user. Phase 1 includes broad app-cache trimming and ART compilation; neither can be restored to its exact prior state. Review the complete plan and explicitly approve it before changes. Keep a way to restore reversible settings and do not remove packages whose purpose you do not understand.

## What it does

- Checks that ADB is installed and that exactly one authorized device is selected.
- Captures a PRE snapshot with device details, active packages, RAM, animation scales, and the settings required for rollback.
- Matches active packages against [`presets/safe_debloat.json`](presets/safe_debloat.json). `safe` matches are proposed for removal; `caution` entries are shown but never removed automatically. Critical package-name components are also protected in code.
- Runs Phase 1 sequentially after explicit approval: ART speed-profile compilation, cached-process limit, app-cache trimming, Doze and scan settings, then app-error reporting.
- Keeps safe-package removal optional: asks about each `safe` match individually and uninstalls only selected packages for Android user 0.
- Presents Phase 2 after Phase 1: animations at `0.5x`, animations off, window blur off, or unchanged stock visuals.
- Asks you to test the phone. Rollback restores packages and captured settings where possible. Cache trimming and ART compilation cannot be fully undone. Answering `y` captures a POST snapshot and writes a comparison report.

PocketTune does **not** change the system partition or perform a synthetic performance benchmark. The report compares available RAM, active package counts, animation scales, selected settings, and Phase 1 command outcomes, then explains metric direction and gives an explicit “inconclusive” overall performance assessment. It does not measure storage freed or prove a performance improvement.

## Requirements

- Python 3.10 or newer.
- Android SDK Platform-Tools (`adb`) installed and available on `PATH`.
- USB debugging enabled on the phone, a data-capable USB connection, and the debugging authorization prompt accepted.

Install Platform-Tools using the [official Android instructions](https://developer.android.com/tools/releases/platform-tools). On Windows, install the appropriate USB driver if the device is not detected.

Check the connection before running PocketTune:

```text
adb devices
```

The device must show the state `device`, not `unauthorized` or `offline`. If more than one device is connected, choose one explicitly:

```powershell
$env:ANDROID_SERIAL = "DEVICE_SERIAL"
```

```sh
export ANDROID_SERIAL="DEVICE_SERIAL"
```

## Run

From the PocketTune directory:

```text
python pocket_tune.py
```

Review the optional package candidates and select only the apps you want to remove. The CLI summarizes Phase 1, the selected package removals, and the irreversible cache/ART limitations, then asks for explicit confirmation. Once Phase 1 completes, select one Phase 2 visual option. Test calls, messages, mobile data, Wi-Fi, Bluetooth, camera, notifications, the launcher, and Settings before answering the final prompt.

To leave the phone unchanged, answer `n` to the Phase 1 confirmation. If the PRE animation scales, required system settings, or Doze baseline cannot be read, PocketTune stops before applying changes.

## Snapshots, reports, and recovery

PocketTune creates `snapshots/` when needed:

- `snapshot_PRE.json` — baseline device information and metrics.
- `snapshot_POST.json` — captured after you confirm the phone is working.
- `evaluation_report.md` — PRE/POST comparison, settings changes, Phase 1 outcomes, and rollback limitations.
- `backup_packages_*.json` — package IDs recorded before package-removal operations.

To view an evaluation report, open [`index.html`](index.html) in a browser and choose `snapshots/evaluation_report.md`. The viewer runs locally without dependencies, explains the direction of the RAM/package/animation metrics, and labels overall performance as inconclusive without direct benchmarks.

If you answer `n` to “Test your device now. Is everything working fine?”, PocketTune restores removed packages and captured settings during the current run. It reports an incomplete rollback when any operation could not be restored. Keep the terminal open until rollback finishes. App-cache trimming and ART compilation are not reversible.

If the process is interrupted or rollback is incomplete, restore a package for user 0 with:

```text
adb shell cmd package install-existing PACKAGE_ID
```

Restore the three animation scales manually using the values in `snapshots/snapshot_PRE.json`:

```text
adb shell settings put global window_animation_scale VALUE
adb shell settings put global transition_animation_scale VALUE
adb shell settings put global animator_duration_scale VALUE
```

The package backup is a list of installed package IDs; it is not an automatic restore script or a record of which packages were removed. PRE snapshots also record baseline global settings and Doze state for recovery, but cannot restore app caches or the prior ART compilation state. Snapshots can contain device identifiers, so do not publish or commit them without reviewing and redacting them.

## Preset safety

Package availability and behavior vary across manufacturers, carriers, regions, and firmware versions. The preset intentionally includes `caution` entries for review only. The hardcoded guard prevents package IDs containing selected critical components (such as System UI, Settings, launcher, and phone-related components) from being uninstalled, but it is not a complete Android safety policy. Verify each package on your specific device and keep important data backed up.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for evidence requirements when proposing preset changes.

## Project layout

```text
core/                     ADB checks, device inspection, package operations,
                          two-phase optimization, animation tuning, and reports
presets/safe_debloat.json Candidate package records and risk labels
pocket_tune.py            Interactive CLI entry point
snapshots/                Runtime-generated local data (not source files)
```

## Development checks

The project uses only the Python standard library. Check syntax with:

```text
python -m compileall -q pocket_tune.py core tests
```

Run the unit tests with:

```text
python -m unittest discover -s tests -v
```

The tests mock ADB commands and do not require a connected device.

Do not run the interactive CLI against a personal device as a syntax check; the CLI can modify package availability and system animation settings.
