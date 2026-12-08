"""Safe preset loading and reversible package operations."""

from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PRESET_PATH = ROOT / "presets" / "safe_debloat.json"
SNAPSHOTS_DIR = ROOT / "snapshots"
PROTECTED_COMPONENTS = {
    "systemui", "settings", "launcher", "home", "quickstep", "trebuchet",
    "phone", "dialer", "incallui", "telecom", "packageinstaller", "permissioncontroller",
}
PACKAGE_PATTERN = re.compile(r"^[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+$")


def load_safe_preset(preset_path: str | Path = PRESET_PATH) -> list[dict[str, str]]:
    """Load and validate the JSON array of package records."""
    try:
        data: Any = json.loads(Path(preset_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read safe debloat preset: {exc}") from exc
    if not isinstance(data, list):
        raise ValueError("safe_debloat.json must contain a JSON array.")
    records: list[dict[str, str]] = []
    for index, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(f"Preset entry {index} must be an object.")
        package = item.get("package", item.get("package_id"))
        name, risk = item.get("name"), item.get("risk")
        if not isinstance(package, str) or not PACKAGE_PATTERN.fullmatch(package):
            raise ValueError(f"Preset entry {index} has an invalid package ID.")
        if not isinstance(name, str) or not isinstance(risk, str) or risk not in {"safe", "caution", "protected"}:
            raise ValueError(f"Preset entry {index} needs a name and risk safe/caution/protected.")
        records.append({"package": package, "name": name, "risk": risk})
    return records


def _is_protected(package: str) -> bool:
    return any(part.lower() in PROTECTED_COMPONENTS for part in package.split("."))


def scan_candidates(
    installed_packages: list[str], preset_path: str | Path = PRESET_PATH
) -> dict[str, list[dict[str, str]]]:
    """Match active packages against the preset and the hardcoded guard list."""
    installed = {item.removeprefix("package:").strip() for item in installed_packages if isinstance(item, str)}
    records = {record["package"]: record for record in load_safe_preset(preset_path)}
    result: dict[str, list[dict[str, str]]] = {"SAFE_TO_REMOVE": [], "CAUTION": [], "PROTECTED": []}
    for package in sorted(installed & records.keys()):
        record = records[package]
        if _is_protected(package) or record["risk"] == "protected":
            result["PROTECTED"].append(record)
        elif record["risk"] == "safe":
            result["SAFE_TO_REMOVE"].append(record)
        else:
            result["CAUTION"].append(record)
    return result


def _run_adb(*args: str) -> subprocess.CompletedProcess[str] | None:
    command = ["adb"]
    serial = os.environ.get("ANDROID_SERIAL")
    if serial:
        command.extend(["-s", serial])
    command.extend(args)
    try:
        return subprocess.run(command, capture_output=True, text=True, check=False, timeout=30)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"ADB command failed: {exc}")
        return None


def save_package_backup() -> Path:
    """Save installed package IDs before changes and return the backup path."""
    result = _run_adb("shell", "pm", "list", "packages")
    if result is None or result.returncode != 0:
        raise RuntimeError(f"Could not create package backup: {result.stderr.strip() if result else 'ADB failed'}")
    packages = sorted({
        line.strip().removeprefix("package:") for line in result.stdout.splitlines()
        if line.strip().startswith("package:")
    })
    if not packages:
        raise RuntimeError("ADB returned an empty package list; refusing changes without a valid backup.")
    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    path = SNAPSHOTS_DIR / f"backup_packages_{stamp}.json"
    path.write_text(json.dumps(packages, indent=2) + "\n", encoding="utf-8")
    return path


def uninstall_package(pkg: str) -> bool:
    """Uninstall a package for user 0 after safety validation and backup."""
    pkg = pkg.strip()
    if not PACKAGE_PATTERN.fullmatch(pkg):
        print(f"Refusing invalid package ID: {pkg!r}")
        return False
    if _is_protected(pkg):
        print(f"Refusing to uninstall critical system package: {pkg}")
        return False
    try:
        save_package_backup()
    except (OSError, RuntimeError) as exc:
        print(exc)
        return False
    result = _run_adb("shell", "pm", "uninstall", "-k", "--user", "0", pkg)
    if result and result.returncode == 0 and "success" in result.stdout.lower():
        return True
    detail = (result.stdout + " " + result.stderr).strip() if result else "ADB execution failed"
    print(f"Could not uninstall {pkg}: {detail}")
    return False


def restore_package(pkg: str) -> bool:
    """Restore a package previously uninstalled for user 0."""
    pkg = pkg.strip()
    if not PACKAGE_PATTERN.fullmatch(pkg):
        print(f"Refusing invalid package ID: {pkg!r}")
        return False
    result = _run_adb("shell", "cmd", "package", "install-existing", pkg)
    output = (result.stdout + " " + result.stderr).lower() if result else ""
    if result and result.returncode == 0 and ("installed" in output or "success" in output):
        return True
    print(f"Could not restore {pkg}: {output.strip() or 'ADB execution failed'}")
    return False
