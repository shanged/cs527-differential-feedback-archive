"""Human-written environment probe for pytest-7168; not model evidence."""

import subprocess
import sys


def test_bad_repr_does_not_crash_pytest_reporting(tmp_path):
    case = tmp_path / "test_bad_repr.py"
    case.write_text(
        "class Broken:\n"
        "    def __getattribute__(self, name):\n"
        "        raise RuntimeError('attribute failed')\n"
        "    def __repr__(self):\n"
        "        raise RuntimeError('repr failed')\n"
        "def test_access():\n"
        "    Broken().attr\n",
        encoding="utf-8",
    )
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(case)],
        cwd=tmp_path, capture_output=True, text=True, timeout=20,
    )
    output = completed.stdout + completed.stderr
    assert completed.returncode == 1 and "INTERNALERROR" not in output
