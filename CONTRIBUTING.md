# Contributing to PocketTune

Thanks for helping make PocketTune safer and more useful across Android devices. Contributions are welcome for package presets, platform support, ADB workflows, documentation, and device compatibility reports.

## Before you start

- Search existing issues and pull requests to avoid duplicate work.
- For larger changes, open an issue first to discuss the approach.
- Keep changes focused and explain the user impact in your pull request.
- Never include personal data, device serial numbers, account details, or unredacted ADB logs.

## Adding debloat package entries

Submit package entries with a confirmed package ID and a clear app name. Use the record format in `presets/safe_debloat.json`:

```json
{
  "package_id": "com.example.optionalapp",
  "name": "Optional Example App",
  "risk": "caution"
}
```

Use these risk labels carefully:

- `safe`: tested as removable for the documented device and Android build, with no loss of essential functions. “Safe” does not mean every owner wants the app removed.
- `caution`: optional or replaceable, but may affect an OEM feature, account, carrier service, regional behavior, or app integration. Unknown packages belong here until investigated.
- `protected`: required for core phone, Settings, launcher, System UI, emergency, connectivity, package installation, or permission functions. Do not propose removal.

For every new entry, include in the pull request description:

1. Device manufacturer, model, region/carrier, Android version, and OEM skin/build when known.
2. The exact package ID as reported by `adb shell pm list packages`.
3. What the package does and why it belongs in the selected risk category.
4. How removal was checked, which features were tested, and whether `adb shell cmd package install-existing <package_id>` restored it successfully.
5. Links to useful upstream documentation or independent references when available.

Do not label a package `safe` based only on its name, a single generic list, or the fact that ADB accepted the uninstall command. Avoid broad wildcard rules. Carrier and OEM packages often vary by country, firmware, and model; list each verified package ID and scope it in the name or pull request notes. If an entry is only verified on one device, use `caution` until it has broader confirmation.

## Adding operating system support

- Keep platform-specific behavior isolated and preserve Windows, Linux, and macOS support where practical.
- Use argument arrays with `subprocess` rather than shell-constructed command strings.
- Handle missing tools, timeouts, nonzero exit codes, and different command output formats with clear messages.
- Document any required drivers, permissions, or platform-specific setup steps.
- Include a manual verification recipe that maintainers can follow on the target operating system.

## Improving ADB scripts and workflows

- Prefer reversible commands and create a recoverable package/settings backup before changing device state.
- Never bypass the protected package checks or silently apply `caution` entries.
- Make destructive or device-changing actions explicit to the user and report partial failures.
- Preserve device selection when multiple ADB devices are connected.
- Do not commit credentials, personal logs, generated snapshots, or local device data.

## Reporting device compatibility

Open an issue with:

- PocketTune version and host operating system.
- Device manufacturer/model, country or carrier, Android version, and ROM/build identifier if available.
- A concise description of what worked, what failed, and steps to reproduce it.
- Relevant ADB output with serial numbers, usernames, phone numbers, tokens, and other personal details removed.
- Whether the issue is fixed by restoring the affected package or setting.

Compatibility reports are especially useful after testing a preset on a clean boot, checking everyday functions (calls, messages, mobile data, Wi-Fi, Bluetooth, camera, notifications, launcher, and Settings), and confirming that rollback works.

## Pull request checklist

- [ ] The change has a clear description and scope.
- [ ] Package IDs and risk labels have evidence and device context.
- [ ] Documentation and examples match the current behavior.
- [ ] No personal data, device identifiers, generated snapshots, or secrets are included.
- [ ] Any device-changing behavior includes a recovery path.
