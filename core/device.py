"""Android device information collection over ADB."""

from __future__ import annotations

import math
import re
import subprocess
from dataclasses import dataclass, field
from typing import Any

ANIMATION_SETTINGS = (
    "window_animation_scale",
    "transition_animation_scale",
    "animator_duration_scale",
)


@dataclass
class DeviceSpecs:
    """Collected device properties and active user packages."""

    serial: str | None = None
    model: str | None = None
    brand: str | None = None
    android_version: str | None = None
    android_api_level: int | None = None
    total_ram_mb: int | None = None
    available_ram_mb: int | None = None
    installed_packages: list[str] = field(default_factory=list)
    animation_scales: dict[str, float | None] = field(default_factory=dict)

    @property
    def sdk_api_level(self) -> int | None:
        return self.android_api_level

    @property
    def enabled_packages(self) -> list[str]:
        return self.installed_packages

    def _adb(self, *args: str, timeout: float = 20) -> str:
        command = ["adb"]
        if self.serial:
            command.extend(["-s", self.serial])
        command.extend(args)
        try:
            result = subprocess.run(command, capture_output=True, text=True, check=False, timeout=timeout)
        except (OSError, subprocess.SubprocessError) as exc:
            raise RuntimeError(f"ADB command failed ({' '.join(args)}): {exc}") from exc
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or result.stdout.strip() or f"ADB command {' '.join(args)} failed")
        return result.stdout.strip()

    def _getprop(self, prop: str) -> str | None:
        return self._adb("shell", "getprop", prop).strip() or None

    @staticmethod
    def parse_meminfo(meminfo: str) -> tuple[int | None, int | None]:
        """Parse /proc/meminfo values while accepting vendor unit variants."""
        values_kib: dict[str, float] = {}
        pattern = re.compile(r"^(MemTotal|MemAvailable|MemFree|Buffers|Cached):\s*([\d.,]+)\s*([A-Za-z]*)", re.I)
        factors = {"": 1.0, "kb": 1.0, "kib": 1.0, "mb": 1024.0, "mib": 1024.0,
                   "gb": 1048576.0, "gib": 1048576.0, "b": 1 / 1024, "bytes": 1 / 1024}
        for line in meminfo.splitlines():
            match = pattern.match(line.strip())
            if not match:
                continue
            name, raw, unit = match.groups()
            try:
                number = float(raw.replace(",", "."))
            except ValueError:
                continue
            if unit.lower() in factors and math.isfinite(number) and number >= 0:
                values_kib[name.lower()] = number * factors[unit.lower()]
        total = values_kib.get("memtotal")
        available = values_kib.get("memavailable")
        if available is None:
            fallback = sum(values_kib.get(key, 0) for key in ("memfree", "buffers", "cached"))
            available = fallback or None
        return (round(total / 1024) if total is not None else None,
                round(available / 1024) if available is not None else None)

    def collect(self) -> "DeviceSpecs":
        self.model = self._getprop("ro.product.model")
        self.brand = self._getprop("ro.product.brand")
        self.android_version = self._getprop("ro.build.version.release")
        raw_api = self._getprop("ro.build.version.sdk")
        try:
            self.android_api_level = int(raw_api) if raw_api else None
        except ValueError:
            self.android_api_level = None
        self.total_ram_mb, self.available_ram_mb = self.parse_meminfo(
            self._adb("shell", "cat", "/proc/meminfo")
        )
        package_output = self._adb("shell", "pm", "list", "packages", "-e")
        self.installed_packages = sorted({
            line.strip().removeprefix("package:")
            for line in package_output.splitlines()
            if line.strip().startswith("package:")
        })
        self.animation_scales = {}
        for setting in ANIMATION_SETTINGS:
            try:
                raw = self._adb("shell", "settings", "get", "global", setting).strip()
                self.animation_scales[setting] = float(raw) if raw and raw.lower() != "null" else None
            except (RuntimeError, ValueError):
                self.animation_scales[setting] = None
        return self

    def get_device_metrics(self) -> dict[str, Any]:
        """Collect and return a JSON-serializable metrics mapping."""
        self.collect()
        return {
            "serial": self.serial, "model": self.model, "brand": self.brand,
            "android_version": self.android_version, "android_api_level": self.android_api_level,
            "total_ram_mb": self.total_ram_mb, "available_ram_mb": self.available_ram_mb,
            "installed_packages": list(self.installed_packages),
            "enabled_packages": list(self.installed_packages),
            "animation_scales": dict(self.animation_scales),
        }
