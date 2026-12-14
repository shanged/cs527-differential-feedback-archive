"""Predeclared V35 resource tiers; no relaxation of candidate acceptance."""
from .budget import BudgetLimits


BUDGET_TIERS = {
    'standard': (4, 60000, 16000, .05),
    'input': (4, 120000, 16000, .05),
    'expanded': (8, 120000, 32000, .10),
}


def project_ledger_options(profile):
    """Explicit V37 development allowance; earlier/default limits stay intact.

    The cumulative journal is retained. Raising the call count does not reset
    charges or draw on the separately authorized final-evaluation allowance.
    """
    return {'max_calls': 1200, 'max_cost_usd': 5.0} if profile == 'v37' else {}


def experiment_limits(tier):
    if tier not in BUDGET_TIERS:
        raise ValueError('unknown V35 budget tier')
    return BudgetLimits(*BUDGET_TIERS[tier])


def validate_experiment_limits(limits):
    if (limits.max_calls, limits.max_input_tokens, limits.max_output_tokens,
            limits.max_cost_usd) not in BUDGET_TIERS.values():
        raise ValueError('V35 resource settings require an exact predeclared budget tier')
