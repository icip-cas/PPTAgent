from collections.abc import AsyncIterator
from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml
from typer.testing import CliRunner

from deeppresenter.cli import app, commands
from deeppresenter.cli.common import LOCAL_BASE_URL, LOCAL_MODEL, REQUIRED_LLM_KEYS
from deeppresenter.cli.model import uses_local_model
from deeppresenter.main import AgentLoop, InputRequest
from deeppresenter.utils.config import DeepPresenterConfig


def _agents(base_url: str | None) -> dict[str, dict[str, str | None]]:
    return {
        key: {"base_url": base_url, "model": LOCAL_MODEL, "api_key": "test"}
        for key in REQUIRED_LLM_KEYS
    }


@pytest.mark.parametrize("key", REQUIRED_LLM_KEYS)
def test_any_required_agent_can_use_the_bundled_server(key: str) -> None:
    agents = _agents("https://gateway.example/v1")
    agents[key]["base_url"] = f" {LOCAL_BASE_URL}/ "
    config = DeepPresenterConfig(file_path="test.yaml", **agents)
    assert uses_local_model(config)


@pytest.mark.parametrize(
    "url",
    [
        None,
        "http://localhost:8317/v1",
        "http://127.0.0.1:8317/v1",
        "http://localhost:7811/v1",
        "http://127.0.0.1:7811/proxy/v1",
        "https://127.0.0.1:7811/v1",
        "https://localhost.example/v1",
        f"{LOCAL_BASE_URL}/models",
        f"https://gateway.example/?target={LOCAL_BASE_URL}",
    ],
)
def test_other_endpoints_do_not_start_the_bundled_server(url: str | None) -> None:
    config = DeepPresenterConfig(file_path="test.yaml", **_agents(url))
    assert not uses_local_model(config)


@pytest.mark.parametrize("url", ["http://localhost:8317/v1", LOCAL_BASE_URL])
def test_generate_starts_only_the_configured_bundled_server(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    config_file = tmp_path / "config.yaml"
    config_file.write_text(yaml.safe_dump(_agents(url)), encoding="utf-8")
    monkeypatch.setattr(commands, "CONFIG_FILE", config_file)
    monkeypatch.setattr(commands, "is_onboarded", lambda: True)
    start = Mock(return_value=None)
    monkeypatch.setattr(commands, "setup_inference", start)
    monkeypatch.setattr("deeppresenter.main.WORKSPACE_BASE", tmp_path)

    async def run(self: AgentLoop, request: InputRequest) -> AsyncIterator[Path]:
        source = tmp_path / "generated.pptx"
        source.write_bytes(b"sample")
        yield source

    monkeypatch.setattr(AgentLoop, "run", run)
    output = tmp_path / "out.pptx"
    result = CliRunner().invoke(app, ["generate", "Hello", "-o", str(output)])
    assert result.exit_code == 0, result.output
    assert output.read_bytes() == b"sample"
    assert start.call_count == int(url == LOCAL_BASE_URL)
