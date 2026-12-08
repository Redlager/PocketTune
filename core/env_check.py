"""Cross-platform checks for ADB and connected Android devices."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess


def check_adb_installed() -> bool:
    """Return whether ADB is available on PATH; print setup steps if missing."""
    if shutil.which("adb") or shutil.which("adb.exe"):
        return True
    print("ADB was not found in PATH. Install Android SDK Platform-Tools:")
    print("  Download: https://developer.android.com/tools/releases/platform-tools")
    system = platform.system()
    if system == "Windows":
        print(r"  Extract platform-tools (for example, to C:\Android\platform-tools).")
        print("  Add that folder to Environment Variables > Path, then reopen your terminal.")
    elif system == "Darwin":
        print("  Or install with Homebrew: brew install android-platform-tools")
        print("  If extracted manually, add the platform-tools directory to PATH in ~/.zshrc.")
    else:
        print("  Debian/Ubuntu: sudo apt install android-sdk-platform-tools")
        print('  For a manual install, add it to PATH, e.g. export PATH="$PATH:$HOME/Android/Sdk/platform-tools"')
    return False


def get_connected_device() -> str:
    """Return the selected authorized device serial or raise an actionable error."""
    if not check_adb_installed():
        raise RuntimeError("Install Android Platform-Tools and add adb to PATH, then rerun PocketTune.")
    try:
        result = subprocess.run(["adb", "devices"], capture_output=True, text=True, check=False, timeout=15)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"Could not run 'adb devices': {exc}") from exc
    if result.returncode != 0:
        raise RuntimeError(f"ADB could not list devices: {result.stderr.strip() or 'unknown ADB error'}")

    authorized: list[str] = []
    unauthorized: list[str] = []
    offline: list[str] = []
    for line in result.stdout.splitlines()[1:]:
        columns = line.split()
        if len(columns) < 2:
            continue
        serial, state = columns[0], columns[1]
        if state == "device":
            authorized.append(serial)
        elif state == "unauthorized":
            unauthorized.append(serial)
        elif state == "offline":
            offline.append(serial)

    if not authorized:
        if unauthorized:
            raise RuntimeError("Device unauthorized. Unlock it and accept the USB debugging prompt, then retry.")
        if offline:
            raise RuntimeError("Device is offline. Reconnect the USB cable and check its connection mode.")
        raise RuntimeError("No Android device detected. Enable USB debugging and connect your device.")
    requested = os.environ.get("ANDROID_SERIAL")
    if requested:
        if requested in authorized:
            return requested
        raise RuntimeError(f"ANDROID_SERIAL={requested!r} is not an authorized connected device.")
    if len(authorized) > 1:
        raise RuntimeError("Multiple devices connected: " + ", ".join(authorized)
                           + ". Set ANDROID_SERIAL to select one.")
    return authorized[0]


def check_device_connected() -> list[str]:
    """Compatibility helper returning authorized device serials."""
    if not check_adb_installed():
        return []
    try:
        result = subprocess.run(["adb", "devices"], capture_output=True, text=True, check=False, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return []
    if result.returncode:
        return []
    return [columns[0] for line in result.stdout.splitlines()[1:]
            if len(columns := line.split()) >= 2 and columns[1] == "device"]
