def require_positive(value: int) -> int:
    # Demonstration of the reported bug: zero is incorrectly accepted.
    if value < 0:
        raise ValueError("value must be positive")
    return value


try:
    require_positive(0)
except ValueError:
    pass
else:
    raise AssertionError("zero was accepted")

