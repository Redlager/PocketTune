# PocketTune

PocketTune is a small, reversible Android debloating and animation-tuning CLI. It uses the Android Debug Bridge (ADB), requires no root access, and has no third-party Python dependencies.

> **Use at your own risk.** A package marked `safe` is only a candidate, not a guarantee for every device, region, Android version, or user. Read the matched package list before approving changes. Keep a way to restore your device and do not remove packages whose purpose you do not understand.

## What it does

- Checks that ADB is installed and that exactly one authorized device is selected.
- Captures a PRE snapshot with device details, active packages, RAM, and animation scales.
- Matches active packages against [`presets/safe_debloat.json`](presets/safe_debloat.json). `safe` matches are proposed for removal; `caution` entries are shown but never removed automatically. Critical package-name components are also protected in code.
- Asks about each `safe` match individually, then requires final confirmation before uninstalling the selected packages for Android user 0 and setting the three global animation scales to `0.5x`.
- Asks you to test the phone. Answering `n` attempts to reinstall packages removed in this run and restore the original scales. Answering `y` captures a POST snapshot and writes a comparison report.

PocketTune does **not** change the system partition, alter Doze/background-process limits, or perform a synthetic performance benchmark. The report compares available RAM, active package counts, and animation settings; observed results vary by device and workload.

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

Review each proposed package removal and select only the apps you want to remove. The CLI then summarizes your selection and asks for final confirmation. After applying the changes, test calls, messages, mobile data, Wi-Fi, Bluetooth, camera, notifications, the launcher, and Settings before answering the final prompt.

To leave the phone unchanged, answer `n` to the initial optimization confirmation. If the PRE animation scales cannot be read, PocketTune stops before applying any changes because it cannot guarantee animation rollback.

## Snapshots, reports, and recovery

PocketTune creates `snapshots/` when needed:

- `snapshot_PRE.json` — baseline device information and metrics.
- `snapshot_POST.json` — captured after you confirm the phone is working.
- `evaluation_report.md` — PRE/POST comparison.
- `backup_packages_*.json` — package IDs recorded before package-removal operations.

To view an evaluation report, open [`index.html`](index.html) in a browser and choose `snapshots/evaluation_report.md`. The viewer runs locally without dependencies and presents the report's recorded PRE/POST metrics. Comparisons alone do not prove an overall performance improvement.

If you answer `n` to “Test your device now. Is everything working fine?”, PocketTune attempts a full rollback for changes completed during the current run. It prints whether rollback completed or was incomplete. Keep the terminal open until rollback finishes.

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

The package backup is a list of installed package IDs; it is not an automatic restore script or a record of which packages were removed. Snapshots can contain device identifiers, so do not publish or commit them without reviewing and redacting them.

## Preset safety

Package availability and behavior vary across manufacturers, carriers, regions, and firmware versions. The preset intentionally includes `caution` entries for review only. The hardcoded guard prevents package IDs containing selected critical components (such as System UI, Settings, launcher, and phone-related components) from being uninstalled, but it is not a complete Android safety policy. Verify each package on your specific device and keep important data backed up.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for evidence requirements when proposing preset changes.

## Project layout

```text
core/                     ADB checks, device inspection, package operations,
                          animation tuning, and snapshots/reports
presets/safe_debloat.json Candidate package records and risk labels
pocket_tune.py            Interactive CLI entry point
snapshots/                Runtime-generated local data (not source files)
```

## Development checks

The project uses only the Python standard library. Check syntax with:

```text
python -m compileall pocket_tune.py core
```

Run the unit tests with:

```text
python -m unittest discover -s tests -v
```

The tests mock ADB commands and do not require a connected device.

Do not run the interactive CLI against a personal device as a syntax check; the CLI can modify package availability and system animation settings.
