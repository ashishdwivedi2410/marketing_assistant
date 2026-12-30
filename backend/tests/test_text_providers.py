"""Each text and image provider sends the right request and reads the reply correctly.

The real SDK clients are swapped for small fakes, so no API keys are needed.
"""

import base64
from types import SimpleNamespace

import httpx
import openai
from app.llm.base import ImageRequest, Message, TextRequest
from app.llm.providers.image.gemini_image import GeminiImageProvider, size_to_aspect_ratio
from app.llm.providers.image.gpt_image import GPTImageProvider
from app.llm.providers.text.claude import ClaudeProvider
from app.llm.providers.text.gemini import GeminiProvider
from app.llm.providers.text.gpt import GPTProvider
from app.llm.providers.text.perplexity import PerplexityProvider


class Recorder:
    """An async function that records its kwargs and returns (or raises) preset values."""

    def __init__(self, *results):
        self.results = list(results)
        self.calls = []

    async def __call__(self, *args, **kwargs):
        self.calls.append(kwargs or (args[0] if args else None))
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def openai_reply(text="ok", model="m", urls=None):
    dump = {"output": [{"content": [{"annotations": [{"url": u} for u in (urls or [])]}]}]}
    return SimpleNamespace(
        output_text=text, model=model, usage=SimpleNamespace(input_tokens=3, output_tokens=4), model_dump=lambda: dump
    )


async def test_gpt_sends_instructions_and_reads_usage(settings):
    create = Recorder(openai_reply("hello", "gpt-6-sol"))
    provider = GPTProvider(settings, client=SimpleNamespace(responses=SimpleNamespace(create=create)))

    result = await provider.generate(TextRequest.from_prompt("Write a hook", system="Be brief", max_tokens=100))

    sent = create.calls[0]
    assert sent["instructions"] == "Be brief"
    assert sent["input"] == [{"role": "user", "content": "Write a hook"}]
    assert sent["max_output_tokens"] == 100 and "temperature" not in sent
    assert (result.text, result.provider, result.usage.output_tokens) == ("hello", "gpt", 4)


async def test_gpt_retries_without_temperature_when_model_rejects_it(settings):
    rejected = openai.BadRequestError(
        "Unsupported parameter: 'temperature'",
        response=httpx.Response(400, request=httpx.Request("POST", "https://api.openai.com/v1/responses")),
        body=None,
    )
    create = Recorder(rejected, openai_reply("fine"))
    provider = GPTProvider(settings, client=SimpleNamespace(responses=SimpleNamespace(create=create)))

    result = await provider.generate(TextRequest.from_prompt("hi", temperature=0.7))

    assert result.text == "fine"
    assert "temperature" in create.calls[0] and "temperature" not in create.calls[1]


async def test_claude_moves_system_messages_and_skips_temperature(settings):
    reply = SimpleNamespace(
        content=[SimpleNamespace(type="text", text="Hi "), SimpleNamespace(type="text", text="there")],
        model="claude-sonnet-5-6",
        usage=SimpleNamespace(input_tokens=1, output_tokens=2),
    )
    create = Recorder(reply)
    provider = ClaudeProvider(settings, client=SimpleNamespace(messages=SimpleNamespace(create=create)))

    request = TextRequest(messages=[Message("system", "Use brand voice"), Message("user", "Write")], system="You write scripts", temperature=0.5)
    result = await provider.generate(request)

    sent = create.calls[0]
    assert sent["system"] == "You write scripts\n\nUse brand voice"
    assert sent["messages"] == [{"role": "user", "content": "Write"}]
    assert "temperature" not in sent
    assert result.text == "Hi there" and result.model == "claude-sonnet-5-6"


async def test_gemini_maps_roles_and_config(settings):
    reply = SimpleNamespace(text="gem", usage_metadata=SimpleNamespace(prompt_token_count=5, candidates_token_count=6))
    generate = Recorder(reply)
    client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate)))
    provider = GeminiProvider(settings, client=client)

    request = TextRequest(messages=[Message("user", "a"), Message("assistant", "b"), Message("user", "c")], system="sys", temperature=0.3)
    result = await provider.generate(request)

    sent = generate.calls[0]
    assert [c.role for c in sent["contents"]] == ["user", "model", "user"]
    assert sent["config"].system_instruction == "sys" and sent["config"].temperature == 0.3
    assert sent["model"] == settings.gemini_model
    assert (result.text, result.usage.input_tokens, result.usage.output_tokens) == ("gem", 5, 6)


async def test_perplexity_uses_preset_and_returns_sources(settings):
    create = Recorder(openai_reply("trend", "perplexity/sonar", urls=["https://a.com", "https://b.com", "https://a.com"]))
    provider = PerplexityProvider(settings, client=SimpleNamespace(responses=SimpleNamespace(create=create)))

    result = await provider.generate(TextRequest.from_prompt("What's trending in fitness?"))

    sent = create.calls[0]
    assert sent["extra_body"] == {"preset": "fast"} and "model" not in sent
    assert result.citations == ["https://a.com", "https://b.com"]


async def test_perplexity_uses_model_when_given(settings):
    create = Recorder(openai_reply())
    provider = PerplexityProvider(settings, client=SimpleNamespace(responses=SimpleNamespace(create=create)))

    await provider.generate(TextRequest.from_prompt("q", model="perplexity/sonar"))

    assert create.calls[0]["model"] == "perplexity/sonar" and "extra_body" not in create.calls[0]


async def test_gpt_image_decodes_base64(settings):
    generate = Recorder(SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(b"PNGDATA").decode())]))
    provider = GPTImageProvider(settings, client=SimpleNamespace(images=SimpleNamespace(generate=generate)))

    result = await provider.generate(ImageRequest(prompt="cover"))

    assert result.images == [b"PNGDATA"]
    assert generate.calls[0]["model"] == settings.openai_image_model and generate.calls[0]["size"] == "1024x1536"


async def test_gemini_image_reads_inline_data(settings):
    part = SimpleNamespace(inline_data=SimpleNamespace(data=b"IMG", mime_type="image/jpeg"))
    reply = SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=None), part]))])
    generate = Recorder(reply)
    provider = GeminiImageProvider(settings, client=SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate))))

    result = await provider.generate(ImageRequest(prompt="cover", size="1024x1536"))

    assert result.images == [b"IMG"] and result.mime_type == "image/jpeg"
    assert generate.calls[0]["config"].image_config.aspect_ratio == "2:3"


def test_size_to_aspect_ratio():
    assert size_to_aspect_ratio("1080x1920") == "9:16"
    assert size_to_aspect_ratio("auto") is None


def test_providers_report_missing_keys(settings):
    assert not GPTProvider(settings).is_configured()
    assert GPTProvider(settings.model_copy(update={"openai_api_key": "sk-test"})).is_configured()
