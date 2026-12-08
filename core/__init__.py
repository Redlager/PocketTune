"""Core ADB environment and Android device utilities for PocketTune."""

from .device import DeviceSpecs
from .env_check import check_adb_installed, check_device_connected, get_connected_device
from .benchmark import generate_comparison_report, generate_report, take_snapshot
from .debloater import load_safe_preset, restore_package, save_package_backup, scan_candidates, uninstall_package
from .tweaker import restore_scales, restore_tweaks, set_animation_scales

__all__ = [
    "DeviceSpecs",
    "check_adb_installed",
    "check_device_connected",
    "get_connected_device",
    "take_snapshot",
    "generate_comparison_report",
    "generate_report",
    "load_safe_preset",
    "save_package_backup",
    "scan_candidates",
    "uninstall_package",
    "restore_package",
    "set_animation_scales",
    "restore_scales",
    "restore_tweaks",
]
