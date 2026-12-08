"""Snapshot and comparison report generation."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .device import DeviceSpecs

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOTS_DIR = ROOT / "snapshots"


def take_snapshot(stage_name: str, workflow_data: dict[str, Any] | None = None) -> dict[str, Any]:
    """Collect device specs and save them to ``snapshot_<stage_name>.json``."""
    if not stage_name or not stage_name.strip():
        raise ValueError("stage_name must not be empty")
    specs = DeviceSpecs(serial=os.environ.get("ANDROID_SERIAL")).collect()
    snapshot: dict[str, Any] = {
        "stage": stage_name.strip().upper(),
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "device": {
            "serial": specs.serial,
            "model": specs.model,
            "brand": specs.brand,
            "android_version": specs.android_version,
            "android_api_level": specs.android_api_level,
        },
        "total_ram_mb": specs.total_ram_mb,
        "available_ram_mb": specs.available_ram_mb,
        "total_packages": len(specs.installed_packages),
        "active_packages": list(specs.installed_packages),
        "enabled_packages": len(specs.installed_packages),
        "animation_scales": dict(specs.animation_scales),
    }
    if workflow_data is not None:
        snapshot["workflow"] = workflow_data
    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    safe_stage = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in stage_name.strip())
    (SNAPSHOTS_DIR / f"snapshot_{safe_stage}.json").write_text(
        json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return snapshot


def _number(snapshot: dict[str, Any], key: str) -> float | None:
    value = snapshot.get(key)
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _change(before: float | None, after: float | None, lower_is_better: bool = False) -> str:
    if before is None or after is None or before == 0:
        return "N/A"
    amount = ((before - after) if lower_is_better else (after - before)) / abs(before) * 100
    return f"{amount:+.1f}%"


def _format(value: float | None, unit: str = "") -> str:
    return f"{value:.0f}{unit}" if value is not None else "N/A"


def generate_report(pre_snapshot: dict[str, Any], post_snapshot: dict[str, Any]) -> str:
    """Compare snapshots, summarize metric direction, and save and print the report."""
    pre_ram, post_ram = _number(pre_snapshot, "available_ram_mb"), _number(post_snapshot, "available_ram_mb")
    total_ram = _number(post_snapshot, "total_ram_mb") or _number(pre_snapshot, "total_ram_mb")
    ram_gain = ((post_ram - pre_ram) / total_ram * 100
                if pre_ram is not None and post_ram is not None and total_ram and total_ram > 0 else None)
    pre_packages = _number(pre_snapshot, "enabled_packages")
    post_packages = _number(post_snapshot, "enabled_packages")
    rows: list[tuple[str, str, str, str]] = [
        ("Available RAM", _format(pre_ram, " MiB"), _format(post_ram, " MiB"),
         f"{ram_gain:+.1f}% of total" if ram_gain is not None else "N/A"),
        ("Active packages", _format(pre_packages), _format(post_packages),
         _change(pre_packages, post_packages, lower_is_better=True)),
    ]
    pre_scales = pre_snapshot.get("animation_scales") or {}
    post_scales = post_snapshot.get("animation_scales") or {}
    for setting in sorted(set(pre_scales) | set(post_scales)):
        before, after = pre_scales.get(setting), post_scales.get(setting)
        try:
            change = _change(float(before), float(after), lower_is_better=True) if before is not None and after is not None else "N/A"
        except (TypeError, ValueError):
            change = "N/A"
        rows.append((setting, str(before if before is not None else "N/A"),
                     str(after if after is not None else "N/A"), change))

    pre_workflow = pre_snapshot.get("workflow")
    post_workflow = post_snapshot.get("workflow")
    if not isinstance(pre_workflow, dict):
        pre_workflow = {}
    if not isinstance(post_workflow, dict):
        post_workflow = {}
    pre_state = pre_workflow.get("optimization_state")
    post_state = post_workflow.get("optimization_state")
    if not isinstance(pre_state, dict):
        pre_state = {}
    if not isinstance(post_state, dict):
        post_state = {}
    pre_settings = pre_state.get("global_settings")
    post_settings = post_state.get("global_settings")
    if not isinstance(pre_settings, dict):
        pre_settings = {}
    if not isinstance(post_settings, dict):
        post_settings = {}
    for setting in sorted(set(pre_settings) | set(post_settings)):
        before = pre_settings.get(setting)
        after = post_settings.get(setting)
        before_text = str(before) if before is not None else "system default"
        after_text = str(after) if after is not None else "system default"
        change = "Unchanged" if before == after else "Changed"
        rows.append((f"Setting: {setting}", before_text, after_text, change))
    if "device_idle_enabled" in pre_state or "device_idle_enabled" in post_state:
        before_idle = pre_state.get("device_idle_enabled")
        after_idle = post_state.get("device_idle_enabled")
        before_text = str(before_idle).lower() if before_idle is not None else "N/A"
        after_text = str(after_idle).lower() if after_idle is not None else "N/A"
        rows.append((
            "Doze enabled",
            before_text,
            after_text,
            "Unchanged" if before_idle == after_idle else "Changed",
        ))

    lines = [
        "# PocketTune Evaluation Report", "",
        f"- **PRE:** {pre_snapshot.get('timestamp', 'unknown')}",
        f"- **POST:** {post_snapshot.get('timestamp', 'unknown')}", "",
        "| Metric | PRE | POST | Change |", "|---|---:|---:|---:|",
    ]
    lines.extend(f"| {name} | {before} | {after} | {change} |" for name, before, after, change in rows)
    lines.extend(["", "## Interpretation", ""])
    if pre_ram is None or post_ram is None:
        lines.append("- Available RAM could not be compared because one or both values are missing.")
    else:
        ram_delta = post_ram - pre_ram
        if ram_delta > 0:
            ram_direction = f"increased by {ram_delta:.0f} MiB"
        elif ram_delta < 0:
            ram_direction = f"decreased by {abs(ram_delta):.0f} MiB"
        else:
            ram_direction = "was unchanged"
        ram_percentage = f" ({ram_gain:+.1f}% of total RAM)" if ram_gain is not None else ""
        lines.append(
            f"- Available RAM {ram_direction}{ram_percentage}. This is a memory-availability signal, "
            "not a direct performance measurement."
        )
    if pre_packages is None or post_packages is None:
        lines.append("- Active package counts could not be compared because one or both values are missing.")
    else:
        package_delta = post_packages - pre_packages
        if package_delta < 0:
            package_direction = f"{abs(package_delta):.0f} fewer active packages"
        elif package_delta > 0:
            package_direction = f"{package_delta:.0f} more active packages"
        else:
            package_direction = "the active package count was unchanged"
        lines.append(
            f"- {package_direction}. Package count alone does not demonstrate a performance improvement."
        )
    comparable_scales = [
        setting
        for setting in set(pre_scales) & set(post_scales)
        if pre_scales.get(setting) is not None and post_scales.get(setting) is not None
    ]
    changed_scales = [
        setting for setting in comparable_scales
        if pre_scales[setting] != post_scales[setting]
    ]
    if not comparable_scales:
        lines.append("- Animation scales could not be compared because values are missing.")
    elif changed_scales:
        lines.append("- Animation scale settings changed; this report does not measure app responsiveness.")
    elif len(comparable_scales) < 3:
        lines.append("- Available animation scales were unchanged, but some values are missing.")
    else:
        lines.append("- Animation scale settings were unchanged.")
    lines.append(
        "- **Overall performance: inconclusive.** No app-launch, responsiveness, CPU, or battery benchmark was collected."
    )
    phase1_results = post_workflow.get("phase1_results")
    if isinstance(phase1_results, list) and phase1_results:
        lines.extend([
            "",
            "## Phase 1 operations",
            "",
            "| Operation | Command | Result | Reversible |",
            "|---|---|---:|---:|",
        ])
        for result in phase1_results:
            if not isinstance(result, dict):
                continue
            lines.append(
                f"| {result.get('step', 'Unknown')} | `{result.get('command', 'Unknown')}` "
                f"| {'Command succeeded' if result.get('success') else 'Command failed'} "
                f"| {'Yes' if result.get('reversible') else 'No'} |"
            )
        lines.extend([
            "",
            "Step status reflects the ADB exit code; the amount of storage freed is not measured.",
        ])
    visual_choice = post_workflow.get("visual_choice")
    if visual_choice:
        lines.extend(["", f"- **Phase 2 selection:** {visual_choice}"])
    non_reversible = post_workflow.get("non_reversible_steps")
    if isinstance(non_reversible, list) and non_reversible:
        lines.extend([
            "",
            "- **Rollback limitation:** the following steps cannot be fully undone: "
            + ", ".join(str(step) for step in non_reversible)
            + ".",
        ])
    report = "\n".join(lines) + "\n"
    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    (SNAPSHOTS_DIR / "evaluation_report.md").write_text(report, encoding="utf-8")
    print(report, end="")
    return report


def generate_comparison_report(pre_snapshot: dict[str, Any], post_snapshot: dict[str, Any]) -> str:
    """Backward-compatible alias for :func:`generate_report`."""
    return generate_report(pre_snapshot, post_snapshot)
