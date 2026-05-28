from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.ai_summary import summarize_asset


@pytest.mark.asyncio
async def test_summarize_returns_single_sentence() -> None:
    fake_message = MagicMock()
    fake_message.content = [MagicMock(text="A skill that drafts a one-sentence policy brief.")]
    with patch("app.services.ai_summary._client") as client:
        client.messages.create = AsyncMock(return_value=fake_message)
        out = await summarize_asset(
            name="policy-brief-drafter", summary="full long summary", readme="# X"
        )
    assert out.endswith(".")
    assert len(out) <= 200
