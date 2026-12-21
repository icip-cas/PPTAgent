from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from deeppresenter.utils.webview import PlaywrightConverter


@pytest.mark.asyncio
async def test_pdf_skips_printing_when_load_times_out(tmp_path: Path) -> None:
    # Navigation reached network idle while a local script was still running.
    converter = PlaywrightConverter()
    converter.context = AsyncMock()
    page = converter.context.new_page.return_value
    page.wait_for_load_state.side_effect = PlaywrightTimeoutError("still loading")

    page.pdf.side_effect = AssertionError("Printed before the load event")

    with pytest.raises(PlaywrightTimeoutError, match="still loading"):
        await converter.convert_to_pdf(
            [tmp_path / "slide.html"], tmp_path / "preview.pdf", "16:9"
        )
    page.wait_for_load_state.assert_awaited_once_with("load")
    page.pdf.assert_not_awaited()
    page.close.assert_awaited_once()
