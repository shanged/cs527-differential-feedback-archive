"""Human-written, no-API environment probe for pytest-dev__pytest-7373.

This is not a model-generated result and is never included in model prompts.
"""

import subprocess
import sys


def test_skipif_string_uses_each_modules_globals(tmp_path):
    (tmp_path / "test_first.py").write_text(
        'import pytest\nflag = True\n'
        '@pytest.mark.skipif("flag")\n'
        'def test_first():\n    assert False\n',
        encoding="utf-8",
    )
    (tmp_path / "test_second.py").write_text(
        'import pytest\nflag = False\n'
        '@pytest.mark.skipif("flag")\n'
        'def test_second():\n    assert True\n',
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "test_first.py", "test_second.py"],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0
    assert "1 passed, 1 skipped" in result.stdout
