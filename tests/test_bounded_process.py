import sys
import unittest

from differential_feedback.bounded_process import run_bounded_process


class BoundedProcessTests(unittest.TestCase):
    def run_python(self, source, stdin=b"", *, timeout=2, output_bytes=1000):
        return run_bounded_process(
            [sys.executable, "-c", source], stdin,
            timeout_seconds=timeout, output_bytes=output_bytes,
        )

    def test_separate_output_and_stdin(self):
        result = self.run_python(
            "import sys; data=sys.stdin.buffer.read(); "
            "sys.stdout.buffer.write(data); sys.stderr.buffer.write(b'err')", b"hello",
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"hello")
        self.assertEqual(result.stderr, b"err")
        self.assertFalse(result.timed_out or result.output_exceeded)

    def test_timeout_kills_child(self):
        result = self.run_python("import time; time.sleep(5)", timeout=0.1)
        self.assertTrue(result.timed_out)

    def test_combined_output_cap_kills_child(self):
        result = self.run_python(
            "import os; os.write(1, b'a'*5000); os.write(2, b'b'*5000)",
        )
        self.assertTrue(result.output_exceeded)
        self.assertLessEqual(len(result.stdout) + len(result.stderr), 1000)

    def test_rejects_unbounded_input_and_invalid_limits(self):
        with self.assertRaises(ValueError):
            self.run_python("pass", b"x" * 100_001)
        with self.assertRaises(ValueError):
            self.run_python("pass", timeout=0)


if __name__ == "__main__":
    unittest.main()
