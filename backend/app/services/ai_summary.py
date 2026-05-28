from functools import lru_cache

from anthropic import AsyncAnthropic
from anthropic.types import TextBlock

from app.config import get_settings


@lru_cache(maxsize=1)
def _get_client() -> AsyncAnthropic:
    """Return a cached AsyncAnthropic client.

    Initialized on first call rather than at module import time, so tests that
    never call summarize_asset do not require a valid ANTHROPIC_API_KEY.
    """
    return AsyncAnthropic(api_key=get_settings().anthropic_api_key)


async def summarize_asset(*, name: str, summary: str, readme: str) -> str:
    prompt = (
        "You are summarizing a software asset for an internal registry."
        " Return a single sentence of at most 25 words, plain text, no markdown."
        f"\n\nName: {name}\nSummary: {summary}\nREADME excerpt:\n{readme[:2000]}"
    )
    msg = await _get_client().messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=120,
        messages=[{"role": "user", "content": prompt}],
    )
    # Anthropic SDK returns a union of content block types; pull text from TextBlock only.
    first = msg.content[0]
    raw = first.text if isinstance(first, TextBlock) else ""
    text = (raw or "").strip()
    text = text.split("\n", 1)[0].strip()
    if not text.endswith("."):
        text += "."
    return text[:220]
