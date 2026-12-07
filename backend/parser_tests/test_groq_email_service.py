"""Focused mocked tests for Groq error handling and strict output validation."""

from types import SimpleNamespace

import pytest

from app.core.exceptions import AppError, BadRequestError
from app.services import groq_email_service


def _response(content: str, *, prompt_tokens: int = 12, completion_tokens: int = 34) -> object:
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
        usage=SimpleNamespace(
            prompt_tokens=prompt_tokens, completion_tokens=completion_tokens
        ),
    )


@pytest.mark.asyncio
async def test_groq_success_is_validated_and_usage_is_recorded(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeClient:
        def __init__(self, **_: object) -> None:
            self.chat = SimpleNamespace(
                completions=SimpleNamespace(
                    create=lambda **_: _response(
                        '{"subject":"Hello","body":"' + "A" * 80
                        + '","personalization_points":["skill"],"evidence_used":["profile.skills"]}'
                    )
                )
            )

    monkeypatch.setattr(groq_email_service, "get_settings", lambda: SimpleNamespace(
        GROQ_API_KEY="test-key", GROQ_MODEL="openai/gpt-oss-120b", GROQ_MAX_OUTPUT_TOKENS=700
    ))
    monkeypatch.setitem(__import__("sys").modules, "groq", SimpleNamespace(Groq=FakeClient))

    content, input_tokens, output_tokens = await groq_email_service._call_groq("prompt")

    assert content.subject == "Hello"
    assert input_tokens == 12
    assert output_tokens == 34


@pytest.mark.asyncio
async def test_missing_key_does_not_call_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(groq_email_service, "get_settings", lambda: SimpleNamespace(GROQ_API_KEY=""))

    with pytest.raises(AppError, match="GROQ_API_KEY"):
        await groq_email_service._call_groq("prompt")


def test_malformed_provider_output_is_rejected() -> None:
    with pytest.raises(BadRequestError):
        groq_email_service._extract_json("not-json")


def test_rate_limit_has_no_provider_fallback() -> None:
    error = groq_email_service._provider_error(SimpleNamespace(status_code=429))
    assert error.error_code == "groq_free_quota_exhausted"
    assert "fallback" in error.message


def test_timeout_has_informative_error() -> None:
    error = groq_email_service._provider_error(TimeoutError())
    assert error.error_code == "groq_timeout"
