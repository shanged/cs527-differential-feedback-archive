"""Human-written module-scope fixture probe; not model evidence."""

import subprocess
import sys


def test_module_fixture_scope_is_listed(tmp_path):
    case = tmp_path / "test_scope.py"
    case.write_text(
        "import pytest\n"
        "@pytest.fixture(scope='module')\n"
        "def scoped_fixture():\n"
        "    return 1\n"
        "def test_use(scoped_fixture):\n"
        "    assert scoped_fixture == 1\n",
        encoding="utf-8",
    )
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "--fixtures", "-q", str(case)],
        cwd=tmp_path, capture_output=True, text=True, timeout=20,
    )
    lines = [line for line in completed.stdout.splitlines()
             if line.startswith("scoped_fixture")]
    assert completed.returncode == 0 and len(lines) == 1 and "[module scope]" in lines[0]
