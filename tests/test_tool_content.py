import asyncio
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from mcp.types import AudioContent, CallToolResult, ImageContent, TextContent
from openai.types.chat.chat_completion_message_function_tool_call import (
    ChatCompletionMessageFunctionToolCall as ToolCall,
)
from openai.types.chat.chat_completion_message_function_tool_call import (
    Function,
)

from deeppresenter.agents.design import Design
from deeppresenter.agents.env import AgentEnv
from deeppresenter.utils.config import LLM, DeepPresenterConfig
from deeppresenter.utils.typings import Role


def _design(tmp_path: Path, model: str, *, background: bool = False) -> Design:
    servers = tmp_path / "mcp.json"
    servers.write_text("[]")
    llm = LLM(model=model, provider="litellm")
    config = DeepPresenterConfig(
        file_path=str(tmp_path / "config.yaml"),
        mcp_config_file=str(servers),
        async_tool_mode=background,
        research_agent=llm,
        design_agent=llm,
        long_context_model=llm,
    )
    env = AgentEnv(tmp_path, config)
    env.client.sessions["sandbox"] = AsyncMock()
    env._tool_to_server["read_file"] = "sandbox"
    env._server_tools["sandbox"].append("read_file")
    env._tools_dict["read_file"] = {
        "type": "function",
        "function": {"name": "read_file", "parameters": {"type": "object"}},
    }
    return Design(config, env, tmp_path, "en")


def _call(name: str = "read_file", arguments: str = '{"path":"slide.png"}') -> ToolCall:
    return ToolCall(
        id="call1", type="function", function=Function(name=name, arguments=arguments)
    )


def _text(text: str) -> TextContent:
    return TextContent(type="text", text=text)


def _image(data: str) -> ImageContent:
    return ImageContent(type="image", data=data, mimeType="image/png")


@pytest.mark.parametrize("model", ["qwen-vl", "gemini", "claude", "other"])
async def test_multi_block_read_in_design(tmp_path: Path, model: str) -> None:
    agent = _design(tmp_path, model)
    env = agent.agent_env
    url = "https://example.org/example.png"
    result = CallToolResult(
        content=[_text("slide.png"), _image("YQ=="), _text("next"), _image(url)]
    )
    env.client.sessions["sandbox"].call_tool.return_value = result
    (message,) = await agent.execute([_call()])

    assert message.role == (Role.USER if model in ("qwen-vl", "gemini") else Role.TOOL)
    assert message.tool_call_id == "call1"
    assert agent.chat_history[-1] is message
    assert env.tool_history[-1][1] is message
    assert message.has_image
    assert [part["text"] for part in message.content[::2]] == ["slide.png", "next"]
    if model == "claude":
        assert message.content[1::2] == [
            {
                "type": "image",
                "source": {"type": "base64", "media_type": "image/png", "data": "YQ=="},
            },
            {"type": "image", "source": {"type": "url", "url": url}},
        ]
    else:
        assert [part["image_url"]["url"] for part in message.content[1::2]] == [
            "data:image/png;base64,YQ==",
            url,
        ]


@pytest.mark.parametrize(
    "data", ["data:image/jpeg;base64,YQ==", "http://example.org/a.jpg"]
)
async def test_preformatted_image(tmp_path: Path, data: str) -> None:
    env = _design(tmp_path, "other").agent_env
    env.client.sessions["sandbox"].call_tool.return_value = CallToolResult(
        content=[_image(data)]
    )
    message = await env.tool_execute(_call())
    assert message.content == [{"type": "image_url", "image_url": {"url": data}}]


async def test_cutoff_is_per_text_block(tmp_path: Path) -> None:
    env = _design(tmp_path, "other").agent_env
    env.cutoff_len = 8
    texts = ["first\nlong text", "second\nmore text"]

    def preview() -> CallToolResult:
        return CallToolResult(
            content=[_text(texts[0]), _image("YQ=="), _text(texts[1])], isError=True
        )

    env.register_tool(preview)
    message = await env.tool_execute(_call("preview", "{}"))
    assert message.is_error
    assert env.timing_dict["preview"].error_count == 1
    for index, text in zip([0, 2], texts, strict=True):
        short = message.content[index]["text"]
        assert short.startswith(text.splitlines()[0]) and "truncated" in short
        assert any(
            str(p) in short and p.read_text() == text
            for p in tmp_path.glob("preview_*.txt")
        )


async def test_gather_keeps_text_format(tmp_path: Path) -> None:
    env = _design(tmp_path, "other", background=True).agent_env
    for key in ("a", "b"):
        result = CallToolResult(content=[_text(key), _text("ok")])
        env._async_tool_tasks[key] = asyncio.create_task(
            asyncio.sleep(0, result=result)
        )
    message = await env.tool_execute(_call("gather", "{}"))
    assert message.text == "`a` result:\na\nok\n\n`b` result:\nb\nok"
    assert not message.has_image


async def test_gather_keeps_mixed_results(tmp_path: Path) -> None:
    env = _design(tmp_path, "other", background=True).agent_env
    result = CallToolResult(content=[_text("slide"), _image("YQ==")])
    env._async_tool_tasks["task_0001"] = asyncio.create_task(
        asyncio.sleep(0, result=result)
    )
    message = await env.tool_execute(_call("gather", "{}"))
    assert not message.is_error
    assert "task_0001" in message.text and "slide" in message.text
    assert message.content[-1]["image_url"]["url"] == "data:image/png;base64,YQ=="


@pytest.mark.parametrize(
    "content",
    [
        [],
        [_text("note"), AudioContent(type="audio", data="YQ==", mimeType="audio/wav")],
    ],
)
async def test_rejects_empty_or_unsupported_results(
    tmp_path: Path, content: list
) -> None:
    env = _design(tmp_path, "other").agent_env
    env.client.sessions["sandbox"].call_tool.return_value = CallToolResult(
        content=content
    )
    with pytest.raises(ValueError):
        await env.tool_execute(_call())
    assert not env.tool_history
