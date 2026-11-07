"""Human-written environment probe for pytest-5413; not model evidence."""

import pytest


def test_captured_exception_string_keeps_multiline_message():
    message = "A\nB\nC"
    with pytest.raises(LookupError) as captured:
        raise LookupError(message)
    assert message in str(captured)
