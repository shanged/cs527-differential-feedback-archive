"""V31: remove an exact duplicate, preserving all unique repair evidence."""
from copy import deepcopy

from .ini_control import ini_revision_context


CONTROL_FIELDS = ('control_verdict', 'control_reasoning', 'control_quote')


def compact_duplicate_assessment(context):
    if not isinstance(context, dict) or not isinstance(context.get('feedback'), dict):
        return context
    feedback = context['feedback']
    review, assessment = feedback.get('review'), feedback.get('control_assessment')
    if not isinstance(review, dict) or not isinstance(assessment, dict) \
            or set(assessment) != set(CONTROL_FIELDS) \
            or any(name not in review or not isinstance(assessment[name], str)
                or not isinstance(review[name], str) or assessment[name] != review[name] for name in CONTROL_FIELDS):
        return context
    result = deepcopy(context)
    # These exact values remain in feedback.review. No code, observation,
    # quotation, verdict, reasoning or provenance is truncated or synthesized.
    result['feedback'].pop('control_assessment')
    return result


def compact_revision_context(context, events, *, calls_remaining, generations_remaining):
    return compact_duplicate_assessment(ini_revision_context(context, events,
        calls_remaining=calls_remaining, generations_remaining=generations_remaining))
