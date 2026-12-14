"""Private-key launcher checks; no provider requests are made."""

import importlib.util
import io
from contextlib import redirect_stderr
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "run_v2_arm", PROJECT_ROOT / "scripts" / "run_v2_arm.py")
assert SPEC is not None and SPEC.loader is not None
LAUNCHER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LAUNCHER)


class V2ArmLauncherTests(unittest.TestCase):
    def test_preview_does_not_forward_an_existing_key(self):
        with tempfile.TemporaryDirectory(dir=PROJECT_ROOT / "tests") as folder:
            root = Path(folder)
            (root / "config").mkdir()
            shutil.copyfile(PROJECT_ROOT / "config/approved_issues.json",
                            root / "config/approved_issues.json")
            with patch.object(LAUNCHER, "ROOT", root), \
                 patch.object(sys, "argv", ["run_v2_arm.py", "pytest-dev__pytest-7432",
                                            "baseline"]), \
                 patch.dict(LAUNCHER.os.environ, {"OPENAI_API_KEY": "fake-secret"}), \
                 patch.object(LAUNCHER.subprocess, "run",
                              return_value=subprocess.CompletedProcess([], 0)) as run:
                self.assertEqual(LAUNCHER.main(), 0)
            self.assertNotIn("OPENAI_API_KEY", run.call_args.kwargs["env"])
            self.assertNotIn("--send", run.call_args.args[0])

    def test_live_key_stays_in_child_environment_and_requires_limit(self):
        with tempfile.TemporaryDirectory(dir=PROJECT_ROOT / "tests") as folder:
            root = Path(folder)
            (root / "config").mkdir()
            shutil.copyfile(PROJECT_ROOT / "config/approved_issues.json",
                            root / "config/approved_issues.json")
            (root / ".env").write_text("OPENAI_API_KEY=fake-secret\n", encoding="ascii")
            with patch.object(LAUNCHER, "ROOT", root), \
                 patch.object(sys, "argv", ["run_v2_arm.py", "pytest-dev__pytest-7432",
                                            "differential", "--live",
                                            "--provider-limit-confirmed"]), \
                 patch.object(LAUNCHER.subprocess, "run",
                              return_value=subprocess.CompletedProcess([], 0)) as run:
                self.assertEqual(LAUNCHER.main(), 0)
            self.assertEqual(run.call_args.kwargs["env"]["OPENAI_API_KEY"], "fake-secret")
            self.assertNotIn("fake-secret", " ".join(run.call_args.args[0]))
            self.assertIn("--confirm-provider-limit", run.call_args.args[0])
            (root / ".env").write_text("OPENAI_API_KEY=a\nOTHER=b\n", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "one OPENAI_API_KEY"):
                LAUNCHER._private_key(root / ".env")

    def test_manual_launcher_stops_when_batch_lock_exists(self):
        with tempfile.TemporaryDirectory(dir=PROJECT_ROOT / "tests") as folder:
            root = Path(folder)
            (root / "runs/generation").mkdir(parents=True)
            (root / "runs/generation/batch.lock").write_text("pid=12345\n", encoding="ascii")
            with patch.object(LAUNCHER, "ROOT", root), \
                 patch.object(sys, "argv", ["run_v2_arm.py", "pytest-dev__pytest-7432",
                                            "baseline", "--live", "--provider-limit-confirmed"]), \
                 patch.object(LAUNCHER.subprocess, "run") as run, \
                 io.StringIO() as errors, redirect_stderr(errors):
                with self.assertRaises(SystemExit):
                    LAUNCHER.main()
                self.assertIn("another batch owns", errors.getvalue())
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
