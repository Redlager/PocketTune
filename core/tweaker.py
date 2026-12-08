"""Android animation settings controls with rollback support."""

from __future__ import annotations

import math
import os
import subprocess
from typing import Any

ANIMATION_SETTINGS = (
    "window_animation_scale",
    "transition_animation_scale",
    "animator_duration_scale",
)


def _adb(*args: str) -> subprocess.CompletedProcess[str] | None:
    command = ["adb"]
    serial = os.environ.get("ANDROID_SERIAL")
    if serial:
        command.extend(["-s", serial])
    command.extend(args)
    try:
        return subprocess.run(command, capture_output=True, text=True, check=False, timeout=20)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"ADB command failed: {exc}")
        return None


def set_animation_scales(scale: float) -> bool:
    """Set all three global animation scales to a finite non-negative value."""
    try:
        value = float(scale)
    except (TypeError, ValueError):
        print("Animation scale must be a number from 0 to 10.")
        return False
    if not math.isfinite(value) or not 0 <= value <= 10:
        print("Animation scale must be a number from 0 to 10.")
        return False
    success = True
    for setting in ANIMATION_SETTINGS:
        result = _adb("shell", "settings", "put", "global", setting, str(value))
        if result is None or result.returncode != 0:
            success = False
            print(f"Could not set {setting}: {result.stderr.strip() if result else 'ADB failed'}")
    return success


def restore_scales(original_scales: dict[str, Any]) -> bool:
    """Restore values from a direct mapping or a snapshot containing scales."""
    values = original_scales.get("animation_scales", original_scales)
    if not isinstance(values, dict):
        print("Original animation scales are not a valid mapping.")
        return False
    success = True
    for setting in ANIMATION_SETTINGS:
        raw = values.get(setting)
        try:
            scale = float(raw) if raw is not None and not isinstance(raw, bool) else math.nan
        except (ValueError, TypeError):
            scale = math.nan
        if not math.isfinite(scale) or scale < 0:
            print(f"No valid baseline value for {setting}; cannot restore it.")
            success = False
            continue
        result = _adb("shell", "settings", "put", "global", setting, str(scale))
        if result is None or result.returncode != 0:
            print(f"Could not restore {setting}: {result.stderr.strip() if result else 'ADB failed'}")
            success = False
    return success


def restore_tweaks(baseline_settings: dict[str, Any]) -> bool:
    """Backward-compatible alias for :func:`restore_scales`."""
    return restore_scales(baseline_settings)
