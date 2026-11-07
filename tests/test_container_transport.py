from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from differential_feedback.bounded_process import BoundedResult
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.container_transport import run_fixed_python_container


IMAGE_ID = "sha256:" + "a" * 64
CONTAINER_ID = "b" * 64


class ContainerTransportTests(unittest.TestCase):
    def setUp(self):
        self.plan = ContainerPlan(IMAGE_ID)

    @patch("differential_feedback.container_transport.inspect_local_image")
    @patch("differential_feedback.container_transport.run_bounded_process")
    def test_command_is_pinned_and_no_mount_or_network(self, bounded, inspect):
        inspect.return_value = {"ok": True}
        bounded.return_value = BoundedResult(0, b"ok", b"", False, False)
        result = run_fixed_python_container(self.plan, "print('ok')", b"{}")
        self.assertEqual(result.process.stdout, b"ok")
        command = bounded.call_args.args[0]
        self.assertEqual(command[0:2], ("docker", "run"))
        self.assertIn("--network=none", command)
        self.assertIn("--pull=never", command)
        self.assertNotIn("--mount", command)
        self.assertIn(IMAGE_ID, command)
        self.assertEqual(command[-2:], ("-c", "print('ok')"))
        self.assertEqual(bounded.call_args.args[1], b"{}")

    @patch("differential_feedback.container_transport.subprocess.run")
    @patch("differential_feedback.container_transport.inspect_local_image")
    @patch("differential_feedback.container_transport.run_bounded_process")
    def test_timeout_removes_only_created_container(self, bounded, inspect, docker):
        inspect.return_value = {"ok": True}

        def timed_out(command, payload, **kwargs):
            cidfile = Path(command[command.index("--cidfile") + 1])
            cidfile.write_text(CONTAINER_ID + "\n", encoding="ascii")
            return BoundedResult(-9, b"", b"", True, False)

        bounded.side_effect = timed_out
        docker.return_value = subprocess.CompletedProcess([], 0)
        result = run_fixed_python_container(self.plan, "print('ok')", b"")
        self.assertTrue(result.process.timed_out)
        self.assertEqual(docker.call_args.args[0],
                         ["docker", "container", "rm", "--force", CONTAINER_ID])

    @patch("differential_feedback.container_transport.inspect_local_image")
    @patch("differential_feedback.container_transport.run_bounded_process")
    def test_no_image_or_missing_id_fails_closed(self, bounded, inspect):
        inspect.return_value = {"ok": False}
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            run_fixed_python_container(self.plan, "print('ok')", b"")
        bounded.assert_not_called()
        inspect.return_value = {"ok": True}
        bounded.return_value = BoundedResult(-9, b"", b"", True, False)
        with self.assertRaisesRegex(RuntimeError, "cleanup cannot be verified"):
            run_fixed_python_container(self.plan, "print('ok')", b"")

    @patch("differential_feedback.container_transport.subprocess.run")
    @patch("differential_feedback.container_transport.inspect_local_image")
    @patch("differential_feedback.container_transport.run_bounded_process")
    def test_failed_cleanup_is_reported(self, bounded, inspect, docker):
        inspect.return_value = {"ok": True}

        def over_limit(command, payload, **kwargs):
            Path(command[command.index("--cidfile") + 1]).write_text(CONTAINER_ID, encoding="ascii")
            return BoundedResult(-9, b"", b"", False, True)

        bounded.side_effect = over_limit
        docker.side_effect = [
            subprocess.CompletedProcess([], 1, b"", b"permission denied"),
            subprocess.CompletedProcess([], 1, b"", b"permission denied"),
        ]
        with self.assertRaisesRegex(RuntimeError, "cleanup could not be verified"):
            run_fixed_python_container(self.plan, "print('ok')", b"")


if __name__ == "__main__":
    unittest.main()
