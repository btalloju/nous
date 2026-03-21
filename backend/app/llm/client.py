import os
import litellm
from typing import AsyncIterator, Any

from app.config import settings

# Set API keys from config
if settings.gemini_api_key:
    os.environ["GEMINI_API_KEY"] = settings.gemini_api_key
if settings.openai_api_key:
    os.environ["OPENAI_API_KEY"] = settings.openai_api_key
if settings.anthropic_api_key:
    os.environ["ANTHROPIC_API_KEY"] = settings.anthropic_api_key

litellm.drop_params = True


async def chat_completion(
    messages: list[dict],
    model: str | None = None,
    tools: list[dict] | None = None,
    stream: bool = False,
    response_format: dict | None = None,
    **kwargs,
) -> Any:
    model = model or settings.default_model
    params = dict(
        model=model,
        messages=messages,
        stream=stream,
        **kwargs,
    )
    if tools:
        params["tools"] = tools
    if response_format:
        params["response_format"] = response_format

    return await litellm.acompletion(**params)


async def stream_chat_completion(
    messages: list[dict],
    model: str | None = None,
    **kwargs,
) -> AsyncIterator[str]:
    """Yield text delta strings from a streaming LiteLLM completion."""
    model = model or settings.default_model
    stream = await litellm.acompletion(
        model=model,
        messages=messages,
        stream=True,
        **kwargs,
    )
    async for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta


async def embed_text(texts: list[str], model: str | None = None) -> list[list[float]]:
    model = model or settings.embedding_model
    response = await litellm.aembedding(model=model, input=texts)
    return [item["embedding"] for item in response.data]
