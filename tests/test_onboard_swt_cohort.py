import json
from pathlib import Path
import tempfile
import unittest

from scripts.onboard_swt_cohort import run_cohort


class BulkOnboardingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        directory = self.root / "config" / "cohorts"
        directory.mkdir(parents=True)
        self.request = directory / "new_cohort.cohort.json"
        self.request.write_text(json.dumps({"version": 1,
                                            "study_id": "new_cohort",
                                            "issues": [
                                                {"issue_url":
                                                 "https://github.com/pytest-dev/pytest/issues/8900",
                                                 "base_commit": "a" * 40,
                                                 "image_id": "sha256:" + "c" * 64},
                                                {"issue_url":
                                                 "https://github.com/pytest-dev/pytest/issues/8901",
                                                 "base_commit": "b" * 40,
                                                 "image_id": "sha256:" + "d" * 64}]}),
                                encoding="utf-8")

    def _prepare(self, root, url, commit, image):
        number = url.rsplit("/", 1)[1]
        return {"result": {"instance_id": f"pytest-dev__pytest-{number}",
                           "ready_to_register": True, "written": False}}

    def test_one_failure_prevents_all_writes(self):
        calls = []
        def prepare(root, url, commit, image):
            if url.endswith("8901"):
                raise ValueError("image unavailable")
            return self._prepare(root, url, commit, image)
        result = run_cohort(self.root, self.request, write=True,
                            prepare=prepare, commit=lambda *args: calls.append(args))
        self.assertFalse(result["all_ready"])
        self.assertFalse(result["written"])
        self.assertEqual(result["issues"][1]["error"], "image unavailable")
        self.assertEqual(calls, [])

    def test_ready_cohort_writes_in_declared_order(self):
        calls = []
        def commit(root, package):
            calls.append(package["result"]["instance_id"])
            return {"written": True}
        result = run_cohort(self.root, self.request, write=True,
                            prepare=self._prepare, commit=commit)
        self.assertTrue(result["all_ready"])
        self.assertTrue(result["written"])
        self.assertEqual(calls, ["pytest-dev__pytest-8900",
                                 "pytest-dev__pytest-8901"])

    def test_duplicate_instance_is_rejected_before_write(self):
        calls = []
        def duplicate(root, url, commit, image):
            return {"result": {"instance_id": "pytest-dev__pytest-9000",
                               "ready_to_register": True}}
        with self.assertRaisesRegex(ValueError, "same SWT instance"):
            run_cohort(self.root, self.request, write=True,
                       prepare=duplicate, commit=lambda *args: calls.append(args))
        self.assertEqual(calls, [])

    def test_write_failure_is_reported_as_potentially_partial(self):
        calls = []
        def commit(root, package):
            calls.append(package["result"]["instance_id"])
            if len(calls) == 2:
                raise OSError("registry write interrupted")
            return {"written": True}
        result = run_cohort(self.root, self.request, write=True,
                            prepare=self._prepare, commit=commit)
        self.assertFalse(result["all_ready"])
        self.assertTrue(result["partial_write"])
        self.assertEqual(result["issues"][1]["error"], "registry write interrupted")


if __name__ == "__main__":
    unittest.main()
