from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class BudgetLimits:
    max_calls: int
    max_input_tokens: int
    max_output_tokens: int
    max_cost_usd: float

    def __post_init__(self) -> None:
        if min(self.max_calls, self.max_input_tokens, self.max_output_tokens) < 0 or not math.isfinite(self.max_cost_usd) or self.max_cost_usd < 0:
            raise ValueError("budget limits must be nonnegative")


@dataclass(frozen=True)
class BudgetUsage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0

    def __post_init__(self) -> None:
        if min(self.calls, self.input_tokens, self.output_tokens) < 0 or not math.isfinite(self.cost_usd) or self.cost_usd < 0:
            raise ValueError("budget usage must be nonnegative")


def reserve_call(limits: BudgetLimits, used: BudgetUsage, *, input_tokens: int, output_tokens: int, estimated_cost_usd: float) -> None:
    """Fail closed before an API call using a conservative upper bound."""
    if input_tokens < 0 or output_tokens < 0 or not math.isfinite(estimated_cost_usd) or estimated_cost_usd < 0:
        raise ValueError("reservation must be nonnegative")
    if (used.calls + 1 > limits.max_calls
        or used.input_tokens + input_tokens > limits.max_input_tokens
        or used.output_tokens + output_tokens > limits.max_output_tokens
        or used.cost_usd + estimated_cost_usd > limits.max_cost_usd):
        raise RuntimeError("experiment budget exhausted")
