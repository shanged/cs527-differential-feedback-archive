def require_positive(value: int) -> int:
    # Same buggy implementation and setup as the target demonstration.
    if value < 0:
        raise ValueError("value must be positive")
    return value


assert require_positive(1) == 1

