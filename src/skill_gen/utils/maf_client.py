"""MAF client factory with retry middleware (FR-037) and tracing."""
from __future__ import annotations
import asyncio
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from skill_gen.models.provider import LLMProvider, ProviderConfig
from skill_gen.utils.logging import get_logger
from skill_gen.utils.provider_factory import create_copilot_agent, create_provider

logger = get_logger(__name__)

try:
    from agent_framework import Agent
    _MAF_AVAILABLE = True
except ImportError:
    Agent = None  # type: ignore[assignment,misc]
    _MAF_AVAILABLE = False

_T = TypeVar("_T", bound=BaseModel)

# FR-037: number of retries (in addition to the initial attempt) and the
# exponential backoff base in seconds (delays: 1s, 2s, 4s).
_MAX_RETRIES = 3


class StructuredOutputParseError(RuntimeError):
    """Raised when an LLM response cannot be parsed into the expected model.

    Per FR-037, this is raised only after all retries are exhausted and maps to
    the ``STRUCTURED_OUTPUT_PARSE_FAILURE`` structured error.
    """


def make_completion_agent(
    model_id: str,
    name: str,
    instructions: str,
    provider: ProviderConfig | None = None,
    *,
    prompt_version: str = "unversioned",
) -> "Agent":  # type: ignore[type-arg]
    """Create a MAF agent backed by the given model and provider.

    Routes to the native GitHub Copilot SDK path when
    ``provider.provider == GITHUB_COPILOT``; otherwise creates an
    OpenAI-compatible client.

    The *prompt_version* string is logged at DEBUG so prompt iteration can be
    correlated across runs without changing agent semantics.
    """
    if not _MAF_AVAILABLE:
        raise RuntimeError("MAF not installed. Install agent-framework to use LLM agents.")

    _prov = provider or ProviderConfig()
    logger.debug(
        "make_completion_agent",
        agent_name=name,
        model_id=model_id,
        provider=_prov.provider.value,
        prompt_version=prompt_version,
    )

    if _prov.provider == LLMProvider.GITHUB_COPILOT:
        return create_copilot_agent(  # type: ignore[return-value]
            name=name,
            instructions=instructions,
            model_id=model_id if model_id != "" else None,
        )

    client = create_provider(_prov, model=model_id)
    return client.as_agent(  # type: ignore[attr-defined,no-any-return]
        name=name,
        instructions=instructions,
    )


def _status_code(error: Exception) -> int | None:
    """Best-effort extraction of an HTTP status code from an SDK exception."""
    code = getattr(error, "status_code", None)
    if code is None:
        response = getattr(error, "response", None)
        code = getattr(response, "status_code", None)
    return code if isinstance(code, int) else None


def _is_connection_error(error: Exception) -> bool:
    return type(error).__name__ in {
        "APIConnectionError",
        "APITimeoutError",
        "ConnectError",
        "ConnectTimeout",
        "ReadTimeout",
        "ReadError",
    }


def _is_transient(error: Exception) -> bool:
    """HTTP 5xx, 429, and connection errors are retryable (FR-037)."""
    code = _status_code(error)
    if code is not None and (code == 429 or 500 <= code <= 599):
        return True
    return _is_connection_error(error)


def _retry_after_seconds(error: Exception) -> float | None:
    """Parse a ``Retry-After`` header value (seconds) from a 429 response."""
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", None)
    if not headers:
        return None
    raw = headers.get("retry-after") or headers.get("Retry-After")
    if raw is None:
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def _is_parse_error(error: Exception) -> bool:
    return isinstance(error, ValidationError) or type(error).__name__ == "ValidationError"


async def run_structured(
    agent: Any,
    prompt: str,
    response_format: type[_T],
    *,
    max_retries: int = _MAX_RETRIES,
    sleep: Callable[[float], Awaitable[None]] | None = None,
    agent_name: str = "",
    model_id: str = "",
    prompt_version: str = "unversioned",
) -> _T:
    """Run an agent and return a parsed structured output, with FR-037 retries.

    Retries up to ``max_retries`` times with exponential backoff (1s, 2s, 4s)
    when the response cannot be parsed (``value is None`` or a Pydantic
    ``ValidationError``) or when a transient HTTP error occurs (5xx / connection
    errors). HTTP 429 honors the ``Retry-After`` header. On parse failures that
    exhaust all retries, raises :class:`StructuredOutputParseError`.

    Keyword-only tracing parameters (*agent_name*, *model_id*, *prompt_version*)
    are forwarded to structured log events at DEBUG level so calls can be
    correlated across retries without affecting agent semantics.
    """
    do_sleep = sleep or asyncio.sleep
    last_parse_reason: str | None = None

    trace: dict[str, Any] = {
        "agent_name": agent_name,
        "model_id": model_id,
        "prompt_version": prompt_version,
        "response_format": response_format.__name__,
    }

    logger.debug("run_structured_start", **trace)

    for attempt in range(max_retries + 1):
        try:
            response = await agent.run(prompt, options={"response_format": response_format})
        except Exception as error:  # noqa: BLE001 - classified below
            if _is_transient(error) and attempt < max_retries:
                delay = _retry_after_seconds(error)
                logger.debug(
                    "llm_transient_retry",
                    attempt=attempt + 1,
                    status=_status_code(error),
                    error=str(error),
                    **trace,
                )
                await do_sleep(delay if delay is not None else float(2**attempt))
                continue
            if _is_parse_error(error):
                last_parse_reason = str(error)
                logger.debug(
                    "structured_output_parse_failure",
                    attempt=attempt + 1,
                    error=str(error),
                    **trace,
                )
                if attempt < max_retries:
                    await do_sleep(float(2**attempt))
                    continue
                raise StructuredOutputParseError(
                    f"STRUCTURED_OUTPUT_PARSE_FAILURE after {max_retries} retries: {error}"
                ) from error
            raise

        value = getattr(response, "value", None)
        if value is not None:
            logger.debug("run_structured_success", attempt=attempt + 1, **trace)
            return value  # type: ignore[no-any-return]

        last_parse_reason = "response.value is None"
        logger.debug(
            "structured_output_parse_failure",
            attempt=attempt + 1,
            raw=str(getattr(response, "text", ""))[:2000],
            **trace,
        )
        if attempt < max_retries:
            await do_sleep(float(2**attempt))

    raise StructuredOutputParseError(
        f"STRUCTURED_OUTPUT_PARSE_FAILURE after {max_retries} retries: {last_parse_reason}"
    )

