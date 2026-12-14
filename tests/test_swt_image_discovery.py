import json
import subprocess
import unittest
from unittest.mock import patch

from differential_feedback.swt_image_discovery import discover_local_swt_image


ID = "pytest-dev__pytest-5227"
REPO = "swebench/sweb.eval.x86_64.pytest-dev_1776_pytest-5227"
IMAGE = "sha256:" + "a" * 64


class SwtImageDiscoveryTests(unittest.TestCase):
    def _result(self, *rows):
        return subprocess.CompletedProcess([], 0,
                                           "\n".join(json.dumps(row) for row in rows), "")

    def test_resolves_unique_full_id_not_mutable_tag(self):
        inventory = self._result({"Repository": REPO, "Tag": "latest", "ID": IMAGE},
                                 {"Repository": "other/repo", "ID": "sha256:" + "b" * 64})
        with patch("differential_feedback.swt_image_discovery.subprocess.run",
                   return_value=inventory) as run, \
             patch("differential_feedback.swt_image_discovery.inspect_local_image",
                   return_value={"ok": True}) as inspect:
            self.assertEqual(discover_local_swt_image(ID), IMAGE)
        inspect.assert_called_once_with(IMAGE)
        self.assertIn("--no-trunc", run.call_args.args[0])

    def test_missing_or_ambiguous_image_is_rejected(self):
        for inventory in (
            self._result({"Repository": "other/repo", "ID": IMAGE}),
            self._result({"Repository": REPO, "ID": IMAGE},
                         {"Repository": REPO, "ID": "sha256:" + "b" * 64}),
        ):
            with self.subTest(inventory=inventory.stdout), \
                 patch("differential_feedback.swt_image_discovery.subprocess.run",
                       return_value=inventory):
                with self.assertRaisesRegex(ValueError, "expected one"):
                    discover_local_swt_image(ID)

    def test_short_id_and_failed_inspection_are_rejected(self):
        with patch("differential_feedback.swt_image_discovery.subprocess.run",
                   return_value=self._result({"Repository": REPO, "ID": "abc123"})):
            with self.assertRaisesRegex(ValueError, "complete sha256"):
                discover_local_swt_image(ID)
        with patch("differential_feedback.swt_image_discovery.subprocess.run",
                   return_value=self._result({"Repository": REPO, "ID": IMAGE})), \
             patch("differential_feedback.swt_image_discovery.inspect_local_image",
                   return_value={"ok": False}):
            with self.assertRaisesRegex(ValueError, "failed immutable"):
                discover_local_swt_image(ID)


if __name__ == "__main__":
    unittest.main()
