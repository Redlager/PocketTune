"""PocketTune: a reversible Android debloat and tuning CLI using ADB."""

from __future__ import annotations

import argparse
import os
import sys
import time
from typing import Any

from core.benchmark import generate_report, take_snapshot
from core.debloater import load_safe_preset, restore_package, save_package_backup, scan_candidates, uninstall_package
from core.device import ANIMATION_SETTINGS, DeviceSpecs
from core.env_check import check_adb_installed, get_connected_device
from core.tweaker import restore_scales, set_animation_scales


def _color(text: str, code: str) -> str:
    if os.getenv("NO_COLOR") or not sys.stdout.isatty():
        return text
    return f"\033[{code}m{text}\033[0m"


def _progress(label: str, current: int, total: int) -> None:
    total = max(total, 1)
    width = 24
    filled = round(width * current / total)
    bar = "#" * filled + "-" * (width - filled)
    print(f"\r{label} [{bar}] {current}/{total}", end="\n" if current >= total else "", flush=True)
    time.sleep(0.03)


def _ask_yes_no(prompt: str, default: bool = False) -> bool:
    suffix = "[Y/n]" if default else "[y/N]"
    while True:
        answer = input(f"{prompt} {suffix} ").strip().lower()
        if not answer:
            return default
        if answer in {"y", "yes"}:
            return True
        if answer in {"n", "no"}:
            return False
        print("Please enter y or n.")


def _select_safe_packages(records: list[dict[str, str]]) -> list[dict[str, str]]:
    """Ask before including each safe preset match in the proposed changes."""
    selected: list[dict[str, str]] = []
    for record in records:
        prompt = f"Include {record['name']} ({record['package']}) for removal?"
        if _ask_yes_no(prompt, default=False):
            selected.append(record)
    return selected


def _rollback(removed_packages: list[str], original_scales: dict[str, Any]) -> bool:
    """Restore every successful package removal and the baseline animations."""
    print("\nRolling back applied changes...")
    success = True
    for index, package in enumerate(reversed(removed_packages), start=1):
        if restore_package(package):
            print(f"  Restored {package}")
        else:
            print(_color(f"  Could not restore {package}", "31"))
            success = False
        _progress("Rollback", index, len(removed_packages))
    if not restore_scales(original_scales):
        success = False
    if success:
        print(_color("Rollback completed.", "32"))
    else:
        print(_color("Rollback was incomplete. Review ADB errors and restore remaining items manually.", "31"))
    return success


def run() -> int:
    print(_color("\nPocketTune - Android optimization\n", "1;36"))

    print(_color("[1/6] Checking ADB and device", "1"))
    if not check_adb_installed():
        return 1
    try:
        serial = get_connected_device()
    except RuntimeError as exc:
        print(_color(f"ERROR: {exc}", "31"))
        return 1
    os.environ["ANDROID_SERIAL"] = serial
    print(_color(f"Connected to {serial}.", "32"))

    print(_color("\n[2/6] Capturing baseline", "1"))
    try:
        specs = DeviceSpecs(serial=serial).collect()
        pre_snapshot = take_snapshot("PRE")
    except (RuntimeError, OSError) as exc:
        print(_color(f"Could not capture PRE snapshot: {exc}", "31"))
        return 1
    print(_color("Baseline saved: snapshots/snapshot_PRE.json", "32"))
    missing_scales = [
        setting
        for setting in ANIMATION_SETTINGS
        if pre_snapshot["animation_scales"].get(setting) is None
    ]
    if missing_scales:
        print(_color(
            "Cannot safely continue because ADB did not return baseline animation scales: "
            + ", ".join(missing_scales)
            + ". No device changes were made.",
            "31",
        ))
        return 1

    print(_color("\n[3/6] Checking safe preset matches", "1"))
    try:
        preset = load_safe_preset()
        candidates = scan_candidates(specs.installed_packages)
    except (ValueError, OSError) as exc:
        print(_color(f"Could not load package preset: {exc}", "31"))
        return 1

    safe_records = candidates["SAFE_TO_REMOVE"]
    caution_records = candidates["CAUTION"]
    protected_records = candidates["PROTECTED"]
    print(f"Installed active packages: {len(specs.installed_packages)}")
    print(f"Preset entries: {len(preset)}")
    print(f"{'Risk':<12} {'Package':<48} Name")
    print("-" * 94)
    for category, records in (("SAFE", safe_records), ("CAUTION", caution_records), ("PROTECTED", protected_records)):
        for record in records:
            print(f"{category:<12} {record['package']:<48} {record['name']}")
    if not safe_records and not caution_records and not protected_records:
        print("No preset package IDs were found on this device.")
    if caution_records:
        print(_color("Caution entries are shown for review and will not be removed by this safe preset.", "33"))

    print(_color("\n[4/6] Select safe package removals", "1"))
    selected_records = _select_safe_packages(safe_records)
    print(f"  Selected package removals: {len(selected_records)}")
    for record in selected_records:
        print(f"    {record['package']} - {record['name']}")
    print("  UI animation scales: 0.5x (window, transition, animator)")
    approved = _ask_yes_no("Apply these optimizations?", default=False)
    if not approved:
        print("No changes applied. PRE snapshot is retained for reference.")
        return 0

    try:
        backup_path = save_package_backup()
    except (OSError, RuntimeError) as exc:
        print(_color(f"Cannot continue without a package backup: {exc}", "31"))
        return 1
    print(_color(f"Package backup saved: {backup_path}", "32"))

    print(_color("\n[5/6] Applying optimizations", "1"))
    removed: list[str] = []
    steps = len(selected_records) + 1
    completed = 0
    for record in selected_records:
        package = record["package"]
        if uninstall_package(package):
            removed.append(package)
            print(f"  Removed {package}")
        else:
            print(_color(f"  Failed to remove {package}", "33"))
        completed += 1
        _progress("Progress", completed, steps)

    animation_ok = set_animation_scales(0.5)
    if animation_ok:
        print("Animation scales set to 0.5x.")
    else:
        print(_color("One or more animation settings could not be changed.", "33"))
    completed += 1
    _progress("Progress", completed, steps)

    if not animation_ok or len(removed) != len(selected_records):
        print(_color("An optimization step failed; automatically rolling back.", "33"))
        return 1 if _rollback(removed, pre_snapshot.get("animation_scales", {})) else 2

    print(_color("\n[6/6] Device check and evaluation", "1"))
    print("Test calls, messages, mobile data, Wi-Fi, Bluetooth, camera, notifications, and Settings.")
    if not _ask_yes_no("Test your device now. Is everything working fine?", default=False):
        return 0 if _rollback(removed, pre_snapshot.get("animation_scales", {})) else 2

    try:
        post_snapshot = take_snapshot("POST")
        generate_report(pre_snapshot, post_snapshot)
    except (RuntimeError, OSError) as exc:
        print(_color(f"Could not write POST evaluation: {exc}", "31"))
        return 2
    print(_color("POST snapshot saved: snapshots/snapshot_POST.json", "32"))
    print(_color("Report saved: snapshots/evaluation_report.md", "32"))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Safely debloat and tune an Android phone with non-root ADB.")
    parser.add_argument("--version", action="version", version="PocketTune 0.1.0")
    parser.parse_args(argv)
    try:
        return run()
    except (KeyboardInterrupt, EOFError):
        print("\nInterrupted. Any completed changes can be recovered from the snapshots backup.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
