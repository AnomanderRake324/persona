import json
from decimal import Decimal

import httpx
import pytest

from app.ai import DeepSeek, ProviderError


@pytest.mark.parametrize("evidence,accepted", [(["O"], True), (["N"], False), (["O", "O"], False)])
def test_json_only_transport_and_evidence(evidence, accepted):
    def handle(request):
        assert request.url == "https://api.deepseek.com/chat/completions"
        payload = json.loads(request.content)
        assert payload["max_tokens"] == 900 and payload["response_format"] == {"type": "json_object"}
        assert json.loads(payload["messages"][1]["content"]) == {"current": {"O": 57.2}, "previous": None}
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {
                                    "observations": [
                                        {"text": "Curiosity may vary by context.", "evidence": evidence}
                                    ],
                                    "questions": ["When do you welcome change?"],
                                }
                            )
                        },
                    }
                ],
                "usage": {
                    "prompt_cache_hit_tokens": 10,
                    "prompt_cache_miss_tokens": 40,
                    "completion_tokens": 20,
                },
            },
        )

    provider = DeepSeek(
        "test-key",
        "https://api.deepseek.com",
        "deepseek-flash",
        prices=(Decimal(1), Decimal(2), Decimal(3)),
        transport=httpx.MockTransport(handle),
    )
    if accepted:
        report = provider.generate(locale="en", intent="profile", scores={"O": 57.2}, previous=None)
        assert report.estimated_usd == "0.00015"
    else:
        with pytest.raises(ProviderError):
            provider.generate(locale="en", intent="profile", scores={"O": 57.2}, previous=None)


def test_provider_configuration_and_bounded_retry():
    with pytest.raises(ValueError, match="official"):
        DeepSeek("test-key", "http://api.deepseek.com", "deepseek-flash")
    calls = 0

    def handle(_):
        nonlocal calls
        calls += 1
        return httpx.Response(503)

    p = DeepSeek(
        "test-key", "https://api.deepseek.com", "deepseek-flash", transport=httpx.MockTransport(handle)
    )
    with pytest.raises(ProviderError):
        p.generate(locale="en", intent="profile", scores={"O": 50}, previous=None)
    assert calls == 2
