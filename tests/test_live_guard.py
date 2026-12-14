from pathlib import Path
import tempfile
import unittest

from differential_feedback.live_guard import paid_generation_lock, require_batch_owner


ROOT = Path(__file__).resolve().parents[1]


class LiveGuardTests(unittest.TestCase):
    def test_manual_run_is_blocked_while_batch_child_is_allowed(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            lock = Path(folder) / "batch.lock"
            require_batch_owner(lock, None)
            lock.write_text("pid=12345\n", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "another batch"):
                require_batch_owner(lock, None)
            with self.assertRaisesRegex(ValueError, "another batch"):
                require_batch_owner(lock, "54321")
            require_batch_owner(lock, "12345")

    def test_manual_arm_holds_lock_and_releases_it_after_failure(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            lock = Path(folder) / "batch.lock"
            with self.assertRaisesRegex(RuntimeError, "simulated"):
                with paid_generation_lock(lock, None):
                    self.assertTrue(lock.exists())
                    with self.assertRaisesRegex(ValueError, "another live generation"):
                        with paid_generation_lock(lock, None):
                            pass
                    raise RuntimeError("simulated")
            self.assertFalse(lock.exists())
            with paid_generation_lock(lock, None):
                self.assertTrue(lock.exists())

    def test_batch_child_uses_owner_lock_without_removing_it(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            lock = Path(folder) / "batch.lock"
            with self.assertRaisesRegex(ValueError, "no live lock"):
                with paid_generation_lock(lock, "12345"):
                    pass
            lock.write_text("pid=12345\n", encoding="ascii")
            with paid_generation_lock(lock, "12345"):
                self.assertTrue(lock.exists())
            self.assertTrue(lock.exists())
            with self.assertRaisesRegex(ValueError, "another batch"):
                with paid_generation_lock(lock, "54321"):
                    pass
            lock.write_bytes(b"\xff")
            with self.assertRaisesRegex(ValueError, "another batch"):
                with paid_generation_lock(lock, "12345"):
                    pass
