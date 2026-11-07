"""One-shot OpenAI Responses request; never executes generated tests."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
import re
from typing import Any
from urllib import error, request

from .budget import BudgetLimits, BudgetUsage, reserve_call
from .candidate import (PairCandidate, TargetCandidate, parse_candidate_object,
                        parse_target_candidate_object, validate_candidate, validate_target_candidate)
from .dataset import PublicIssueContext


RESPONSES_URL = "https://api.openai.com/v1/responses"
MAX_RESPONSE_BYTES = 2_000_000
_MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}\Z")

# Fixed first-run rates, checked against OpenAI's GPT-5.6 Luna model page on
# 2026-10-18. Input uses the higher cache-write rate (1.25 x standard input).
# Recheck pricing before a paid run; the provider project hard limit is the
# independent backstop if prices change.
FIRST_RUN_MODEL = "gpt-5.6-luna"
FIRST_RUN_INPUT_USD_PER_MILLION = 0.25
FIRST_RUN_OUTPUT_USD_PER_MILLION = 1.20


@dataclass(frozen=True)
class OneShotConfig:
    model: str
    max_input_tokens: int
    max_output_tokens: int
    max_cost_usd: float
    input_usd_per_million: float
    output_usd_per_million: float

    def __post_init__(self) -> None:
        if not _MODEL_NAME.fullmatch(self.model):
            raise ValueError("model must be a simple OpenAI model ID")
        if not 1 <= self.max_input_tokens <= 100_000:
            raise ValueError("max_input_tokens must be in [1, 100000]")
        if not 16 <= self.max_output_tokens <= 20_000:
            raise ValueError("max_output_tokens must be in [16, 20000]")
        for name in ("max_cost_usd", "input_usd_per_million", "output_usd_per_million"):
            value = getattr(self, name)
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be positive and finite")


def _api_schema(source: dict[str, Any]) -> dict[str, Any]:
    """Keep the supported structural subset of our local candidate schema."""
    if not isinstance(source, dict):
        raise ValueError("schema node must be an object")
    allowed = {"type", "properties", "required", "additionalProperties"}
    ignored = {"$schema", "title", "minLength"}
    unknown = set(source) - allowed - ignored
    if unknown:
        raise ValueError(f"unsupported JSON schema fields: {sorted(unknown)}")
    result = {key: value for key, value in source.items() if key in allowed and key != "properties"}
    if "properties" in source:
        properties = source["properties"]
        if not isinstance(properties, dict):
            raise ValueError("schema properties must be an object")
        result["properties"] = {key: _api_schema(value) for key, value in properties.items()}
    return result


def prepare_request(
    issue: PublicIssueContext,
    instructions: str,
    schema: dict[str, Any],
    config: OneShotConfig,
    *,
    revision_context: dict[str, Any] | None = None,
    format_name: str = "pair_candidate",
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Construct request and conservative local budget estimate, without I/O."""
    if not instructions.strip() or len(instructions) > 20_000:
        raise ValueError("instructions are empty or too large")
    if format_name not in {"pair_candidate", "target_candidate"}:
        raise ValueError("unsupported response format name")
    if not issue.problem_statement.strip() or len(issue.problem_statement) > 20_000:
        raise ValueError("issue statement is empty or too large")
    if revision_context is not None:
        if not isinstance(revision_context, dict):
            raise ValueError("revision_context must be an object")
        input_data: dict[str, Any] = {
            "public_issue": issue.to_dict(),
            "untrusted_revision_context": revision_context,
        }
    else:
        input_data = issue.to_dict()
    input_text = json.dumps(input_data, ensure_ascii=False)
    if len(input_text) > 50_000:
        raise ValueError("revision input is too large")
    payload = {
        "model": config.model,
        "instructions": instructions,
        "input": input_text,
        "max_output_tokens": config.max_output_tokens,
        "reasoning": {"effort": "low"},
        "service_tier": "default",
        "store": False,
        "tools": [],
        "text": {"format": {
            "type": "json_schema", "name": format_name,
            "strict": True, "schema": _api_schema(schema),
        }},
    }
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    # Deliberately overcounts text bytes and adds room for API framing. This is
    # an estimate, not a provider-guaranteed token or dollar ceiling.
    estimated_input_tokens = len(encoded) + 4096
    estimated_cost_usd = (
        estimated_input_tokens * config.input_usd_per_million
        + config.max_output_tokens * config.output_usd_per_million
    ) / 1_000_000
    reserve_call(
        BudgetLimits(1, config.max_input_tokens, config.max_output_tokens, config.max_cost_usd),
        BudgetUsage(),
        input_tokens=estimated_input_tokens,
        output_tokens=config.max_output_tokens,
        estimated_cost_usd=estimated_cost_usd,
    )
    preview = {
        "model": config.model,
        "request_sha256": hashlib.sha256(encoded).hexdigest(),
        "conservative_input_token_estimate": estimated_input_tokens,
        "max_output_tokens": config.max_output_tokens,
        "estimated_cost_usd_at_output_cap": round(estimated_cost_usd, 6),
        "max_cost_usd": config.max_cost_usd,
        "warning": "Input tokens and price are local estimates, not hard billing ceilings; set a provider project hard spend limit.",
    }
    return payload, preview


class _NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def post_once(payload: dict[str, Any], api_key: str, *, opener=None) -> dict[str, Any]:
    """Make exactly one request. No retries, redirects to custom endpoints, or tools."""
    if not api_key or not api_key.strip():
        raise ValueError("OPENAI_API_KEY is missing")
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    req = request.Request(
        RESPONSES_URL,
        data=body,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    if opener is None:
        opener = request.build_opener(_NoRedirect()).open
    try:
        with opener(req, timeout=90) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except error.HTTPError as exc:
        # Surface only the provider's short machine-readable code. Never emit
        # an arbitrary error body, which could contain sensitive request data.
        code = None
        try:
            error_body = exc.read(4097)
            if len(error_body) <= 4096:
                parsed = json.loads(error_body)
                if isinstance(parsed, dict) and isinstance(parsed.get("error"), dict):
                    candidate = parsed["error"].get("code")
                    if isinstance(candidate, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,79}", candidate):
                        code = candidate
        except (OSError, ValueError, TypeError, AttributeError):
            pass
        detail = f" ({code})" if code else ""
        raise RuntimeError(f"OpenAI request failed with HTTP {exc.code}{detail}; no automatic retry") from None
    except error.URLError as exc:
        raise RuntimeError("OpenAI request failed or timed out; it may have been billed, so do not blindly retry") from exc
    except (TimeoutError, OSError) as exc:
        raise RuntimeError("OpenAI request failed or timed out; it may have been billed, so do not blindly retry") from exc
    if len(raw) > MAX_RESPONSE_BYTES:
        raise ValueError("API response exceeds size limit")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("API response must be an object")
    return data


def analyze_response(data: dict[str, Any], config: OneShotConfig, *,
                     candidate_kind: str = "pair") -> dict[str, Any]:
    """Extract one structured candidate and local validation from a response."""
    if candidate_kind not in {"pair", "target"}:
        raise ValueError("unsupported candidate kind")
    usage = data.get("usage")
    actual_cost_usd: float | None = None
    if isinstance(usage, dict):
        input_tokens, output_tokens = usage.get("input_tokens"), usage.get("output_tokens")
        if type(input_tokens) is int and type(output_tokens) is int and input_tokens >= 0 and output_tokens >= 0:
            actual_cost_usd = round((
                input_tokens * config.input_usd_per_million
                + output_tokens * config.output_usd_per_million
            ) / 1_000_000, 6)
    result: dict[str, Any] = {
        "response_id": data.get("id"),
        "served_model": data.get("model"),
        "service_tier": data.get("service_tier"),
        "status": data.get("status"),
        "usage": usage,
        "estimated_cost_from_usage_usd": actual_cost_usd,
        "candidate": None,
        "validation": None,
        "error": None,
    }
    if data.get("status") != "completed":
        result["error"] = "response did not complete"
        return result
    if data.get("model") != config.model:
        result["error"] = "served model differs from requested model; estimated pricing may be wrong"
        return result
    if data.get("service_tier") not in (None, "default"):
        result["error"] = "unexpected service tier; estimated pricing may be wrong"
        return result
    if actual_cost_usd is None:
        result["error"] = "response has no valid usage accounting; estimated pricing is unknown"
        return result
    texts: list[str] = []
    output = data.get("output")
    if not isinstance(output, list):
        result["error"] = "response output is not a list"
        return result
    for item in output:
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        if not isinstance(item.get("content"), list):
            continue
        for content in item["content"]:
            if isinstance(content, dict):
                if content.get("type") == "refusal":
                    result["error"] = "model refused the request"
                    return result
                if content.get("type") == "output_text" and isinstance(content.get("text"), str):
                    texts.append(content["text"])
    if len(texts) != 1:
        result["error"] = "expected exactly one output_text item"
        return result
    if len(texts[0]) > 100_000:
        result["error"] = "model output exceeds candidate size limit"
        return result
    try:
        raw_candidate = json.loads(texts[0])
        candidate: PairCandidate | TargetCandidate = (
            parse_candidate_object(raw_candidate) if candidate_kind == "pair"
            else parse_target_candidate_object(raw_candidate)
        )
    except (ValueError, TypeError, KeyError):
        result["error"] = "invalid candidate JSON or fields"
        return result
    validation = (validate_candidate(candidate) if candidate_kind == "pair"
                  else validate_target_candidate(candidate))
    result["candidate"] = raw_candidate
    result["validation"] = validation.to_dict()
    if not validation.valid:
        result["error"] = "candidate failed local static validation"
    return result
