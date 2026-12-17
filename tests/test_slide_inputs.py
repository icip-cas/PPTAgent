from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from pptagent.apis import CodeExecutor, SlideEditError, _parse_api_call
from pptagent.llms import LLM
from pptagent.utils import _table_markup


def test_literal_arguments() -> None:
    assert _parse_api_call("edit_item(-1, text='hello', data=[True, None])") == (
        "edit_item",
        [-1],
        {"text": "hello", "data": [True, None]},
    )


@pytest.mark.parametrize(
    "text",
    [
        "edit_item(name)",
        "edit_item(other())",
        "edit_item(*[])",
        "edit_item(**{})",
        "edit_item(a=1, a=2)",
        "item.edit(1)",
        "edit_item(1) + 2",
        "edit_item([1][0])",
    ],
)
def test_invalid_calls(text: str) -> None:
    with pytest.raises(SlideEditError):
        _parse_api_call(text)


def test_image_context() -> None:
    executor = CodeExecutor(1)
    handler = Mock()
    executor.registered_functions = {"replace_image": handler}
    slide = SimpleNamespace(slide_idx=1)
    document = object()
    assert (
        executor.execute_actions(
            "replace_image(2, path='a.png')", slide, document, True
        )
        is None
    )
    handler.assert_called_once_with(slide, document, 2, path="a.png")


def test_static_table() -> None:
    markup, css = _table_markup(
        '<table onclick="x"><tr><td>A</td></tr></table>', "td {color: red}"
    )
    assert "<td>A</td>" in markup and "onclick" not in markup
    assert "Content-Security-Policy" in markup and css == "td {color: red}"
    for invalid in ("</style>", "@import", "td {background: url(example)}"):
        with pytest.raises(ValueError):
            _table_markup("", invalid)


@pytest.mark.asyncio
async def test_budget_requests() -> None:
    model = LLM(model="sample", api_key="test", max_completion_tokens=512)
    response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))]
    )
    model.client.chat.completions.create = Mock(return_value=response)
    model("hello")
    assert (
        model.client.chat.completions.create.call_args.kwargs["max_completion_tokens"]
        == 512
    )
    asynchronous = model.to_async()
    asynchronous.client.chat.completions.create = AsyncMock(return_value=response)
    await asynchronous("hello", max_completion_tokens=64)
    assert (
        asynchronous.client.chat.completions.create.call_args.kwargs[
            "max_completion_tokens"
        ]
        == 64
    )


def test_budget_precedence() -> None:
    model = LLM(model="sample", api_key="test", max_completion_tokens=512)
    converted = model.to_async().to_sync()
    options = {}
    converted._apply_budget(options)
    assert options == {"max_completion_tokens": 512}
    for key in ("max_tokens", "max_completion_tokens"):
        options = {key: 128}
        model._apply_budget(options)
        assert options == {key: 128}


@pytest.mark.asyncio
async def test_batch_budget(monkeypatch):
    from pptagent.llms import AsyncLLM

    batch = AsyncMock()
    batch.run.return_value = {
        "result": [
            {
                "id": "sample",
                "created": 1,
                "model": "sample",
                "object": "chat.completion",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": "ok"},
                    }
                ],
            }
        ]
    }
    monkeypatch.setattr("pptagent.llms.Auto", Mock(return_value=batch))
    model = AsyncLLM(
        model="sample", api_key="test", max_completion_tokens=512, use_batch=True
    )
    assert await model("hello") == "ok"
    assert batch.add.await_args.kwargs["max_completion_tokens"] == 512
    await model("hello", max_tokens=32)
    options = batch.add.await_args.kwargs
    assert options["max_tokens"] == 32
    assert "max_completion_tokens" not in options
