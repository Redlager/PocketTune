"""System-state baselines, ordered core optimizations, and visual choices."""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import asdict, dataclass

from .tweaker import set_animation_scales

GLOBAL_SETTINGS = (
    "max_cached_processes",
    "wifi_scan_always_enabled",
    "ble_scan_always_enabled",
    "send_action_app_error",
    "disable_window_blurs",
)

PHASE1_COMMANDS: tuple[tuple[str, tuple[tuple[str, ...], ...], bool], ...] = (
    ("APP_COMPILATION", (("shell", "pm", "compile", "-m", "speed-profile", "-a"),), False),
    ("PROCESS_LIMITS", (("shell", "settings", "put", "global", "max_cached_processes", "8"),), True),
    ("CACHE_TRIM", (("shell", "pm", "trim-caches", "128G"),), False),
    (
        "DOZE_AND_SCANS",
        (
            ("shell", "dumpsys", "deviceidle", "enable"),
            ("shell", "settings", "put", "global", "wifi_scan_always_enabled", "0"),
            ("shell", "settings", "put", "global", "ble_scan_always_enabled", "0"),
        ),
        True,
    ),
    ("TELEMETRY", (("shell", "settings", "put", "global", "send_action_app_error", "0"),), True),
)


@dataclass(frozen=True)
class StepResult:
    step: str
    command: str
    success: bool
    reversible: bool
    detail: str = ""

    def to_dict(self) -> dict[str, str | bool]:
        return asdict(self)


def _run_adb(*args: str, timeout: float = 120) -> subprocess.CompletedProcess[str] | None:
    command = ["adb"]
    serial = os.environ.get("ANDROID_SERIAL")
    if serial:
        command.extend(["-s", serial])
    command.extend(args)
    try:
        return subprocess.run(command, capture_output=True, text=True, check=False, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"ADB command failed: {exc}")
        return None


def _device_idle_enabled(output: str) -> bool:
    states: dict[str, bool] = {}
    for key in ("mLightEnabled", "mDeepEnabled", "mEnabled"):
        match = re.search(rf"\b{key}\s*=\s*(true|false)\b", output, re.IGNORECASE)
        if match:
            states[key] = match.group(1).lower() == "true"
    if "mLightEnabled" in states and "mDeepEnabled" in states:
        if states["mLightEnabled"] != states["mDeepEnabled"]:
            raise RuntimeError("Light and deep Doze have different baselines; refusing an unsafe Doze change.")
        return states["mDeepEnabled"]
    if "mDeepEnabled" in states:
        return states["mDeepEnabled"]
    if "mEnabled" in states:
        return states["mEnabled"]
    raise RuntimeError("Could not read the current Doze state; no optimizations were applied.")


def capture_optimization_baseline() -> dict[str, object]:
    """Read settings needed to restore the requested system tweaks."""
    settings: dict[str, str | None] = {}
    for setting in GLOBAL_SETTINGS:
        result = _run_adb("shell", "settings", "get", "global", setting)
        if result is None or result.returncode != 0:
            raise RuntimeError(f"Could not read baseline for global setting {setting}.")
        value = result.stdout.strip()
        settings[setting] = None if not value or value.lower() == "null" else value

    result = _run_adb("shell", "dumpsys", "deviceidle")
    if result is None or result.returncode != 0:
        raise RuntimeError("Could not read the current Doze state; no optimizations were applied.")
    return {
        "global_settings": settings,
        "device_idle_enabled": _device_idle_enabled(result.stdout),
    }


def set_global_setting(setting: str, value: str) -> bool:
    if setting not in GLOBAL_SETTINGS:
        raise ValueError(f"Unsupported PocketTune setting: {setting}")
    result = _run_adb("shell", "settings", "put", "global", setting, value)
    if result is None or result.returncode != 0:
        detail = result.stderr.strip() if result else "ADB failed"
        print(f"Could not set {setting}: {detail}")
        return False
    return True


def apply_phase1_optimizations() -> list[StepResult]:
    """Run core optimization commands in order and stop at the first failure."""
    results: list[StepResult] = []
    for step, commands, reversible in PHASE1_COMMANDS:
        for args in commands:
            timeout = 600 if step == "APP_COMPILATION" else 120
            result = _run_adb(*args, timeout=timeout)
            success = result is not None and result.returncode == 0
            detail = ""
            if not success:
                detail = (result.stderr or result.stdout).strip() if result else "ADB execution failed"
            command = "adb " + " ".join(args)
            results.append(StepResult(step, command, success, reversible, detail))
            print(f"  {step}: command {'succeeded' if success else 'failed'}")
            if not success:
                if detail:
                    print(f"    {detail}")
                return results
    return results


def apply_visual_choice(choice: int) -> bool:
    if choice == 1:
        return set_animation_scales(0.5)
    if choice == 2:
        return set_animation_scales(0.0)
    if choice == 3:
        return set_global_setting("disable_window_blurs", "1")
    if choice == 4:
        return True
    raise ValueError("Visual choice must be between 1 and 4.")


def restore_optimization_baseline(baseline: dict[str, object]) -> bool:
    """Restore captured global settings and the previous Doze enabled state."""
    raw_settings = baseline.get("global_settings")
    idle_enabled = baseline.get("device_idle_enabled")
    if not isinstance(raw_settings, dict) or not isinstance(idle_enabled, bool):
        print("Optimization baseline is incomplete; system settings cannot be fully restored.")
        return False

    success = True
    for setting in GLOBAL_SETTINGS:
        if setting not in raw_settings:
            print(f"No baseline value for {setting}; cannot restore it.")
            success = False
            continue
        value = raw_settings[setting]
        if value is None:
            args = ("shell", "settings", "delete", "global", setting)
        elif isinstance(value, str):
            args = ("shell", "settings", "put", "global", setting, value)
        else:
            print(f"Invalid baseline value for {setting}; cannot restore it.")
            success = False
            continue
        result = _run_adb(*args)
        if result is None or result.returncode != 0:
            print(f"Could not restore {setting}.")
            success = False

    idle_command = "enable" if idle_enabled else "disable"
    result = _run_adb("shell", "dumpsys", "deviceidle", idle_command)
    if result is None or result.returncode != 0:
        print("Could not restore the original Doze state.")
        success = False
    return success
