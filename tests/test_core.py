import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import call, patch

import pocket_tune
from core import benchmark, debloater, device, env_check, tweaker


def completed(stdout="", returncode=0, stderr=""):
    return subprocess.CompletedProcess([], returncode, stdout, stderr)


class DeviceTests(unittest.TestCase):
    def test_parse_meminfo_uses_total_and_available_memory(self):
        total, available = device.DeviceSpecs.parse_meminfo(
            "MemTotal: 4194304 kB\nMemAvailable: 1024000 kB\n"
        )

        self.assertEqual((total, available), (4096, 1000))

    def test_parse_meminfo_falls_back_to_free_buffers_and_cached(self):
        total, available = device.DeviceSpecs.parse_meminfo(
            "MemTotal: 2048000 kB\nMemFree: 102400 kB\n"
            "Buffers: 51200 kB\nCached: 204800 kB\n"
        )

        self.assertEqual((total, available), (2000, 350))


class EnvironmentTests(unittest.TestCase):
    def test_unauthorized_device_has_actionable_error(self):
        output = "List of devices attached\nphone-1\tunauthorized\n"
        with patch.dict(os.environ, {}, clear=True), \
             patch("core.env_check.check_adb_installed", return_value=True), \
             patch("core.env_check.subprocess.run", return_value=completed(stdout=output)):
            with self.assertRaisesRegex(RuntimeError, "Device unauthorized"):
                env_check.get_connected_device()

    def test_multiple_devices_require_explicit_selection(self):
        output = "List of devices attached\nphone-1\tdevice\nphone-2\tdevice\n"
        with patch.dict(os.environ, {}, clear=True), \
             patch("core.env_check.check_adb_installed", return_value=True), \
             patch("core.env_check.subprocess.run", return_value=completed(stdout=output)):
            with self.assertRaisesRegex(RuntimeError, "Multiple devices connected"):
                env_check.get_connected_device()

    def test_android_serial_selects_an_authorized_device(self):
        output = "List of devices attached\nphone-1\tdevice\nphone-2\tdevice\n"
        with patch.dict(os.environ, {"ANDROID_SERIAL": "phone-2"}, clear=True), \
             patch("core.env_check.check_adb_installed", return_value=True), \
             patch("core.env_check.subprocess.run", return_value=completed(stdout=output)):
            self.assertEqual(env_check.get_connected_device(), "phone-2")


class DebloaterTests(unittest.TestCase):
    def test_scan_groups_risks_and_hardcoded_protected_packages(self):
        records = [
            {"package": "com.example.safeapp", "name": "Safe", "risk": "safe"},
            {"package": "com.example.optional", "name": "Optional", "risk": "caution"},
            {"package": "com.example.vendor", "name": "Vendor", "risk": "protected"},
            {"package": "com.example.settings.service", "name": "Settings", "risk": "safe"},
        ]
        with tempfile.TemporaryDirectory() as directory:
            preset = Path(directory) / "preset.json"
            preset.write_text(json.dumps(records), encoding="utf-8")
            result = debloater.scan_candidates(
                [f"package:{record['package']}" for record in records], preset
            )

        self.assertEqual([item["package"] for item in result["SAFE_TO_REMOVE"]], ["com.example.safeapp"])
        self.assertEqual([item["package"] for item in result["CAUTION"]], ["com.example.optional"])
        self.assertEqual(
            {item["package"] for item in result["PROTECTED"]},
            {"com.example.vendor", "com.example.settings.service"},
        )

    def test_protected_package_is_rejected_before_backup_or_adb(self):
        with patch("core.debloater.save_package_backup") as backup, \
             patch("core.debloater._run_adb") as run_adb, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(debloater.uninstall_package("com.android.settings"))

        backup.assert_not_called()
        run_adb.assert_not_called()

    def test_uninstall_requires_backup_and_uses_expected_adb_arguments(self):
        with patch("core.debloater.save_package_backup") as backup, \
             patch("core.debloater._run_adb", return_value=completed("Success")) as run_adb:
            self.assertTrue(debloater.uninstall_package("com.example.app"))

        backup.assert_called_once()
        run_adb.assert_called_once_with("shell", "pm", "uninstall", "-k", "--user", "0", "com.example.app")

    def test_uninstall_stops_if_backup_fails(self):
        with patch("core.debloater.save_package_backup", side_effect=RuntimeError("backup failed")), \
             patch("core.debloater._run_adb") as run_adb, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(debloater.uninstall_package("com.example.app"))

        run_adb.assert_not_called()

    def test_restore_uses_install_existing_command(self):
        with patch(
            "core.debloater._run_adb",
            return_value=completed("Package com.example.app installed for user: 0"),
        ) as run_adb:
            self.assertTrue(debloater.restore_package("com.example.app"))

        run_adb.assert_called_once_with("shell", "cmd", "package", "install-existing", "com.example.app")


class TweakerTests(unittest.TestCase):
    def test_set_scales_writes_all_three_settings(self):
        with patch("core.tweaker._adb", return_value=completed()) as adb:
            self.assertTrue(tweaker.set_animation_scales(0.5))

        self.assertEqual(
            adb.call_args_list,
            [
                call("shell", "settings", "put", "global", setting, "0.5")
                for setting in tweaker.ANIMATION_SETTINGS
            ],
        )

    def test_invalid_scale_does_not_call_adb(self):
        with patch("core.tweaker._adb") as adb, contextlib.redirect_stdout(io.StringIO()):
            for value in (-0.1, 10.1, float("inf"), float("nan"), "invalid"):
                self.assertFalse(tweaker.set_animation_scales(value))

        adb.assert_not_called()

    def test_restore_rejects_missing_baselines_without_writing_them(self):
        baseline = {
            "window_animation_scale": 1.0,
            "transition_animation_scale": None,
            "animator_duration_scale": None,
        }
        with patch("core.tweaker._adb", return_value=completed()) as adb, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(tweaker.restore_scales(baseline))

        adb.assert_called_once_with(
            "shell", "settings", "put", "global", "window_animation_scale", "1.0"
        )


class RollbackTests(unittest.TestCase):
    def test_rollback_restores_only_removed_packages_in_reverse_order(self):
        removed = ["com.example.first", "com.example.second"]
        baseline = {"window_animation_scale": 1.0}
        with patch("pocket_tune.restore_package", return_value=True) as restore_package, \
             patch("pocket_tune.restore_scales", return_value=True) as restore_scales, \
             patch("pocket_tune._progress"), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(pocket_tune._rollback(removed, baseline))

        self.assertEqual(
            restore_package.call_args_list,
            [call("com.example.second"), call("com.example.first")],
        )
        restore_scales.assert_called_once_with(baseline)

    def test_declining_final_confirmation_applies_no_changes(self):
        record = {"package": "com.example.app", "name": "Example", "risk": "safe"}
        specs = SimpleNamespace(installed_packages=["com.example.app"])
        specs_mock = patch("pocket_tune.DeviceSpecs")
        pre_snapshot = {
            "animation_scales": {setting: 1.0 for setting in device.ANIMATION_SETTINGS}
        }

        with patch.dict(os.environ, {}, clear=True), \
             patch("pocket_tune.check_adb_installed", return_value=True), \
             patch("pocket_tune.get_connected_device", return_value="test-device"), \
             specs_mock as device_specs, \
             patch("pocket_tune.take_snapshot", return_value=pre_snapshot), \
             patch("pocket_tune.load_safe_preset", return_value=[record]), \
             patch("pocket_tune.scan_candidates", return_value={
                 "SAFE_TO_REMOVE": [record], "CAUTION": [], "PROTECTED": []
             }), \
             patch("pocket_tune.save_package_backup") as backup, \
             patch("pocket_tune.uninstall_package") as uninstall, \
             patch("pocket_tune.set_animation_scales") as set_scales, \
             patch("builtins.input", side_effect=["y", "n"]), \
             contextlib.redirect_stdout(io.StringIO()):
            device_specs.return_value.collect.return_value = specs
            result = pocket_tune.run()

        self.assertEqual(result, 0)
        backup.assert_not_called()
        uninstall.assert_not_called()
        set_scales.assert_not_called()


class BenchmarkTests(unittest.TestCase):
    def test_snapshot_is_saved_with_device_metrics(self):
        specs = SimpleNamespace(
            serial="test-device",
            model="Example",
            brand="Test",
            android_version="15",
            android_api_level=35,
            total_ram_mb=4096,
            available_ram_mb=1000,
            installed_packages=["com.example.app"],
            animation_scales={setting: 1.0 for setting in device.ANIMATION_SETTINGS},
        )
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(benchmark, "SNAPSHOTS_DIR", Path(directory)), \
             patch.dict(os.environ, {"ANDROID_SERIAL": "test-device"}, clear=True), \
             patch("core.benchmark.DeviceSpecs") as device_specs:
            device_specs.return_value.collect.return_value = specs
            snapshot = benchmark.take_snapshot(" PRE ")
            saved = json.loads((Path(directory) / "snapshot_PRE.json").read_text(encoding="utf-8"))

        self.assertEqual(snapshot["stage"], "PRE")
        self.assertEqual(saved["device"]["serial"], "test-device")
        self.assertEqual(saved["enabled_packages"], 1)

    def test_report_saves_ram_package_and_animation_comparisons(self):
        pre = {
            "timestamp": "before",
            "total_ram_mb": 3686,
            "available_ram_mb": 989,
            "enabled_packages": 310,
            "animation_scales": {setting: 0.5 for setting in device.ANIMATION_SETTINGS},
        }
        post = {
            "timestamp": "after",
            "total_ram_mb": 3686,
            "available_ram_mb": 753,
            "enabled_packages": 307,
            "animation_scales": {setting: 0.5 for setting in device.ANIMATION_SETTINGS},
        }
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(benchmark, "SNAPSHOTS_DIR", Path(directory)), \
             contextlib.redirect_stdout(io.StringIO()):
            report = benchmark.generate_report(pre, post)
            saved = (Path(directory) / "evaluation_report.md").read_text(encoding="utf-8")

        self.assertEqual(report, saved)
        self.assertIn("| Available RAM | 989 MiB | 753 MiB | -6.4% of total |", report)
        self.assertIn("| Active packages | 310 | 307 | +1.0% |", report)
        for setting in device.ANIMATION_SETTINGS:
            self.assertIn(f"| {setting} | 0.5 | 0.5 | +0.0% |", report)


if __name__ == "__main__":
    unittest.main()
