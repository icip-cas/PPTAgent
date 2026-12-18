<div align="right">
  <details>
    <summary>🌐 Language</summary>
    <div align="center">
      <a href="README.md">English</a>
      | <a href="https://translate.google.com/translate?sl=en&amp;tl=zh-CN&amp;u=https%3A%2F%2Fgithub.com%2Ficip-cas%2FPPTAgent%2Fblob%2Fmain%2Fskills%2Fpptagent%2FREADME.md">简体中文</a>
      | <a href="https://translate.google.com/translate?sl=en&amp;tl=zh-TW&amp;u=https%3A%2F%2Fgithub.com%2Ficip-cas%2FPPTAgent%2Fblob%2Fmain%2Fskills%2Fpptagent%2FREADME.md">繁體中文</a>
    </div>
  </details>
</div>

<h1 align="center">
  <img src="../../resource/pptagent.png" width="300" alt="PPTAgent">
</h1>

<table>
  <tr>
    <td width="33%" valign="top">
      <h3>✍️ Work with your agent</h3>
      <p>Use your existing Claude Code, Codex, or OpenCode model and research tools to turn a brief and source material into slides.</p>
    </td>
    <td width="33%" valign="top">
      <h3>🖼️ Review the result</h3>
      <p>Inspect rendered slides and the exported deck. Update the content and check the result before delivery.</p>
    </td>
    <td width="33%" valign="top">
      <h3>📊 Keep it editable</h3>
      <p>Get an editable PPTX and HTML slide sources that your agent can revise in follow-up requests.</p>
    </td>
  </tr>
</table>

> [!TIP]
> We recommend a native multimodal model such as [Sage S2.1 Flash](#try-sage) for both authoring and visual review. You can also pair a text-only or multimodal authoring model with an [external visual reviewer](#visual-review).

<a id="quick-start"></a>

## Quick Start 🚀

**Requirements:** Linux (including WSL) or macOS, Python 3.11+, [uv](https://docs.astral.sh/uv/getting-started/installation/), npm, and LibreOffice available as `libreoffice` on PATH. On macOS, the upstream converter also uses an installed Google Chrome.

<details>
<summary>Linux and macOS system dependencies</summary>

On Debian/Ubuntu, install npm and LibreOffice before continuing:

```bash
sudo apt-get install npm libreoffice-impress
```

On macOS, install Node.js, LibreOffice, and Google Chrome with Homebrew. The
runtime invokes LibreOffice through the `libreoffice` command, so expose the
Homebrew-provided `soffice` command under that name:

```bash
brew install node
brew install --cask libreoffice google-chrome
ln -sf "$(command -v soffice)" "$(brew --prefix)/bin/libreoffice"
```

</details>

From the repository root:

```bash
cd skills/pptagent
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -m playwright install --with-deps chromium

# Choose claude, codex, or opencode.
.venv/bin/python scripts/install.py --client opencode
.venv/bin/python scripts/pptagent.py doctor
```

The installer prepares Node dependencies and registers this directory with the selected host. Keep the skill directory in place. Its tools use the local virtual environment, so your host does not need to activate it. OpenCode installs a small routing entry at `~/.config/opencode/skills/pptagent`; restart the client after registration.

<a id="try-sage"></a>

## Start with Sage S2.1 Flash

Choose [Sage S2.1 Flash](https://internlm.github.io/Sage-S2.1-Flash/) as the host model in your coding agent. Use a deployment that supports image inputs and tool calls. PPTAgent defaults to `mode: multimodal`: the agent opens the slide renders and the exported deck's contact sheets itself. No `VISUAL_API_KEY` or visual MCP server is needed.

If you already have `skills/pptagent/config.yaml`, set its top-level `mode` to `multimodal`. Otherwise, leave the skill configuration files alone.

### OpenCode example

For a Sage deployment with an OpenAI-compatible Chat Completions endpoint, merge this example into `opencode.json` in your presentation workspace. Replace both occurrences of `SAGE_MODEL_ID` with the exact model ID from your provider. The `model` field selects Sage by default for this project.

```json
{
  "$schema": "https://opencode.ai/config.json",
  "model": "sage/SAGE_MODEL_ID",
  "provider": {
    "sage": {
      "npm": "@ai-sdk/openai-compatible",
      "name": "Sage",
      "options": {
        "baseURL": "{env:SAGE_BASE_URL}",
        "apiKey": "{env:SAGE_API_KEY}"
      },
      "models": {
        "SAGE_MODEL_ID": {
          "name": "Sage S2.1 Flash",
          "tool_call": true,
          "modalities": { "input": ["text", "image"], "output": ["text"] }
        }
      }
    }
  }
}
```

Set `SAGE_BASE_URL` to your provider's API prefix (including `/v1` if required, without `/chat/completions`) and `SAGE_API_KEY` to your key in the launch environment. Keep secrets out of `opencode.json`. Run `opencode` from the workspace and ask Sage to open a local image and describe a visible detail. If it can see the image, [create your first deck](#try-it). If it cannot, check the endpoint's image support and the client's file permissions before proceeding.

<a id="try-atria"></a>

## Alternative: Atria Dawn Preview with an external reviewer

The example below connects **Atria Dawn Preview** to Claude Code or Codex to develop the content and author slide HTML. As a text-only model, Atria uses the [text workflow](#visual-review): set `mode: text` and configure a visual model to review the rendered slides.

> [!TIP]
> **Get a free Token Plan:** [Discovery](https://discovery-home.intern-ai.org.cn/) · [Atria](https://api.atria-asi.ai/). Create an API key in the [Atria console](https://api.atria-asi.ai/console/keys), then follow the example below. See the [official Atria integration guide](https://api.atria-asi.ai/docs#agents) for current service details.

### 1. Check your Atria API key

Set your key in the terminal you will use to launch your client, then send a minimal request:

```bash
export ATRIA_API_KEY="<your-atria-api-key>"

curl -X POST https://api.atria-asi.ai/v1/chat/completions \
  -H "Authorization: Bearer $ATRIA_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Atria-Dawn-Preview",
    "messages": [{"role": "user", "content": "hi"}]
  }'
```

Check that the response contains an assistant reply in `choices[0].message.content`. This checks your key and Chat Completions access; client integration uses the other Atria interfaces below.

### 2. Configure your client and register the skill

Complete [Quick Start](#quick-start) first, then choose your client. Atria supports all three API formats:

| Client | API | Base URL to configure |
| --- | --- | --- |
| The `curl` example | Chat Completions | `https://api.atria-asi.ai/v1` |
| Claude Code | Messages | `https://api.atria-asi.ai` |
| Codex CLI | Responses | `https://api.atria-asi.ai/v1` |

Use the base URL shown for your client; it appends the API path itself. Keep the model ID exactly `Atria-Dawn-Preview`.

<details open>
<summary><strong>Claude Code · Messages API</strong></summary>

From the repository's `skills/pptagent/` directory, register the skill with Claude Code:

```bash
.venv/bin/python scripts/install.py --client claude
```

This creates `~/.claude/skills/pptagent`. Merge the following fields into `~/.claude/settings.json`, preserving your other settings:

```json
{
  "model": "Atria-Dawn-Preview",
  "env": {
    "ANTHROPIC_BASE_URL": "https://api.atria-asi.ai"
  }
}
```

In the terminal where you set `ATRIA_API_KEY`, map the key to Claude Code's gateway credential and launch a new session:

```bash
export ANTHROPIC_AUTH_TOKEN="$ATRIA_API_KEY"
mkdir -p ~/pptagent-demo
cd ~/pptagent-demo
claude
```

The client requests `/v1/messages`. Keep the API key in the launch environment. See [Claude Code settings](https://code.claude.com/docs/en/settings) and [Atria's Claude Code guide](https://api.atria-asi.ai/docs#claude-code).

</details>

<details>
<summary><strong>Codex CLI · Responses API</strong></summary>

From the repository's `skills/pptagent/` directory, register the skill with Codex if you have not already done so:

```bash
.venv/bin/python scripts/install.py --client codex
```

This creates `~/.agents/skills/pptagent`. Merge these settings into `~/.codex/config.toml`. Place `model` and `model_provider` at the top level, before any `[section]` headers; update existing entries instead of duplicating them:

```toml
model = "Atria-Dawn-Preview"
model_provider = "atria"

[model_providers.atria]
name = "Atria"
base_url = "https://api.atria-asi.ai/v1"
env_key = "ATRIA_API_KEY"
wire_api = "responses"
```

In the terminal where you set `ATRIA_API_KEY`, launch a new session:

```bash
mkdir -p ~/pptagent-demo
cd ~/pptagent-demo
codex
```

The client requests `/v1/responses` and reads the key from `ATRIA_API_KEY`. See [Codex custom model providers](https://developers.openai.com/codex/config-advanced/#custom-model-providers) and [Atria's Codex guide](https://api.atria-asi.ai/docs#codex).

</details>

### 3. Start a presentation task

**Set up text-mode visual review before generating the deck:** set `mode: text`, `visual.base_url`, and `visual.model` in the skill's `config.yaml`, and `VISUAL_API_KEY` in its `.env` or environment. Follow the [complete configuration example](#visual-review), then send the [presentation request below](#try-it).

The workflow is **Atria authors HTML → the skill renders images → the external visual model reviews them → Atria fixes reported issues**. The skill also renders and reviews the exported PPTX before final delivery. Its CLI calls the visual API directly and returns structured review results to the text model.

In Claude Code, explicitly invoke `/pptagent` with your request; in Codex, use `$pptagent`. If the skill is unavailable, check the registration path above and start a new client session. The skill's `.env` configures its own tools; set the host's Atria key in the launch terminal as shown above.

<a id="try-it"></a>

## Try It 💬

Open Claude Code or Codex in a separate task folder and ask:

```text
Use the pptagent skill to create a 6-slide presentation on our Q3 results
for a leadership review. Use the files in this folder as source material.
Render and visually review the deck before delivering the editable PPTX.
```

Then iterate in the same task:

```text
Shorten the opening to one slide and make the recommendations more concrete.
Keep the presentation at 6 slides, then rebuild and review the updated deck.
```

**Your deliverable is `answer.pptx`.** The task folder also keeps the HTML slide sources, local assets, rendered previews, and a final review report. Supported layouts are **16:9**, **4:3**, and **A1**.

### From brief to deck

| Step | What happens |
| --- | --- |
| **Write** | Your host agent develops the content and authors HTML slides. |
| **Review** | The host inspects slide renders, or an external visual model reviews them in text mode. |
| **Export** | The converter produces editable PowerPoint slides and checks format constraints. |
| **Deliver** | The exported deck is reviewed, and the CLI verifies that it matches the current sources. |

<a id="configuration"></a>

## Configuration ⚙️

The `mode` setting selects how slides are reviewed, not which model writes them. Use the default `multimodal` mode for native image review. Choose `text` if your host cannot view images or you prefer a separate reviewer. MinerU and search are optional additions for better PDF extraction and source gathering.

| Capability | When it helps | Where to configure it |
| --- | --- | --- |
| **Visual model** | Detect clipping, overlap, unreadable text, and inconsistent layouts in rendered slides. | The skill's `config.yaml` and `.env`. An external model is optional for a host that can inspect images, and required in text mode. |
| **MinerU — optional** | Extract text, tables, formulas, and figures from scanned or complex PDFs. | The host's document-conversion MCP server, using `MINERU_API_KEY` or `MINERU_API_URL`. |
| **Search — optional** | Find recent facts, supporting sources, and images for research-heavy presentations. | The host's existing search tools or a search MCP server, using Tavily or SerpAPI. |

Your authoring model, such as [Sage](#try-sage), stays in the host's configuration. Only text mode uses the skill's `visual` endpoint. Document parsing and retrieval are tools your host can call while preparing the slides.

<a id="visual-review"></a>

### Visual review

| Mode | Visual reviewer | Setup |
| --- | --- | --- |
| **Multimodal — default** | An image-capable host model using its image viewer | Uses the defaults; no local configuration needed. |
| **External review — text-only or multimodal host** | A separate vision model | Set `mode: text` and configure an image-capable OpenAI-compatible endpoint and its API key. |

In text mode, the skill sends rendered slides to the visual API and returns review results to your host model. The optional document and search MCP servers below help the host gather source material.

For first-time text-mode setup, run these commands from `skills/pptagent/`. If you already have local configuration files, edit those instead of replacing them:

```bash
cp config.example.yaml config.yaml
cp .env.example .env
chmod 600 .env
```

You can use a multimodal vision model as a multimodal reviewer and apply for an API token through the [Duanyan (端砚) Token Plan](https://discovery.intern-ai.org.cn/token-plan/home?tabIndex=1). We recommend `deepseek-v4-flash-vision` as the multimodal model.

Edit `config.yaml` as follows, replacing `base_url` with the OpenAI-compatible API base URL shown in your Duanyan console:

```yaml
mode: text

visual:
  base_url: "<OpenAI-compatible API base URL from the Duanyan console>"
  model: "deepseek-v4-flash-vision"
  api_key_env: VISUAL_API_KEY
  timeout_seconds: 300

delivery:
  mode: strict
```

Set your Duanyan API key in the skill's `.env`:

```dotenv
VISUAL_API_KEY=<your-duanyan-api-key>
```

The Token Plan link opens the service console; it is not an API endpoint. Use the console's exact model ID if it differs from `deepseek-v4-flash-vision`. The reviewer must accept image inputs through an OpenAI-compatible Chat Completions API. Set `base_url` to the API prefix, including `/v1` when required; the skill appends `/chat/completions`. `api_key_env` names the environment variable containing the key. Existing environment variables take precedence over `.env`.

Run `.venv/bin/python scripts/pptagent.py doctor` from the skill directory to check local dependencies and required settings. It does not make an API request; the first `review-slides` call checks the actual endpoint. See the [text-mode guide](references/text.md) for the review response format.

### OpenCode setup

Complete [Quick Start](#quick-start), using `--client opencode`. Confirm that
OpenCode discovers the skill:

```bash
opencode debug skill
```

For [Sage in multimodal mode](#try-sage), skip the visual MCP setup below and [start a presentation](#try-it).
For external review with either type of host, first configure the visual endpoint above, then initialize
a separate presentation workspace:

```bash
.venv/bin/python scripts/pptagent.py init \
  --workspace /absolute/path/to/pptagent-demo \
  --slides 6
```

Create `opencode.json` in that workspace. Replace the three absolute paths:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "pptagent-visual": {
      "type": "local",
      "command": [
        "/absolute/path/to/PPTAgent/skills/pptagent/.venv/bin/python",
        "/absolute/path/to/PPTAgent/skills/pptagent/scripts/visual_mcp.py",
        "--workspace",
        "/absolute/path/to/pptagent-demo"
      ],
      "enabled": true,
      "timeout": 1800000
    }
  }
}
```

Start OpenCode in the workspace and verify the server:

```bash
cd /absolute/path/to/pptagent-demo
opencode mcp list
opencode
```

Ask OpenCode to use the `pptagent` skill. During generation it should call
`review_slides`, fix reported issues, build `answer.pptx`, call `review_deck`,
and run `finalize`. The MCP is a local stdio adapter; it does not open a network
port. It reads `config.yaml` and `.env` from the Skill directory. `--config` and
`--env` can select other files when needed.

OpenCode documentation: [Skills](https://opencode.ai/docs/skills/) and
[MCP servers](https://opencode.ai/docs/mcp-servers/).

### MinerU for source documents · optional

MinerU is useful when a presentation starts from papers, scanned reports, or PDFs with complex tables and equations. It improves the material available to the authoring model. For a short brief or existing Markdown, you can use the host's normal file-reading tools.

The installed `pptagent` package includes the `deeppresenter.tools.any2markdown` MCP server. Its `convert_to_markdown` tool uses MinerU for PDFs when configured:

| Setting | Use |
| --- | --- |
| `MINERU_API_KEY` | Hosted MinerU API token; obtain one from [MinerU](https://mineru.net/apiManage/docs). PDF files are uploaded to that service for parsing. |
| `MINERU_API_URL` | Optional self-hosted parsing endpoint. The adapter posts a multipart `pdf` field and expects a ZIP of parsed files; use an endpoint matching that contract. |

Choose one: the hosted API key takes precedence if both are set. Without either setting, the conversion tool uses its standard MarkItDown fallback. You can also parse a document through MinerU separately and place the resulting Markdown and images in your task folder.

After connecting the tool, ask: “Convert `report.pdf` into an empty `research/report/` folder, then use its Markdown and figures as sources for the presentation.” Copy figures used in slides into the task's `assets/` directory.

### Research and retrieval · optional

Use your host's existing search tools if they already meet your needs. For additional search, configure the skill's single local MCP server at `skills/pptagent/scripts/search_mcp.py`. It exposes `search_web`, `fetch_url`, and `download_file`; `search_images` remains available when a legacy provider key is configured.

| Provider | Setting | Use |
| --- | --- | --- |
| [Parallel Search MCP](https://docs.parallel.ai/integrations/mcp/search-mcp.md) | `SEARCH_PROVIDER=parallel` or `auto` with no legacy key | Keyless web search for current presentation sources. |
| [SerpAPI](https://serpapi.com/) | `SERPAPI_KEY` | Google web and image search; selected by `auto` when present. |
| [Tavily](https://www.tavily.com/) | `TAVILY_API_KEY` | Web results and images; selected by `auto` when SerpAPI is not configured. |

`SEARCH_PROVIDER` defaults to `auto`: SerpAPI keeps precedence when its key is set, Tavily is selected when only its key is set, and keyless Parallel Search MCP is used when neither legacy key is configured. Choose `parallel`, `serpapi`, or `tavily` explicitly to select a web provider. A configured provider failure is returned as an error rather than silently falling back. Parallel currently supports web search only; a requested `time_range` is rejected instead of being ignored, and image search remains on the configured legacy provider. The host plans queries and synthesizes the returned sources, so there is no separate `search.model` setting in the skill.

For example: “Find recent primary sources for this topic, record their URLs and dates, and use them to support the presentation's claims.” Search access through a custom model provider depends on the host's available tools; configuring Atria alone does not add a search service.

<details>
<summary><strong>Connect the optional document and search tools · Claude Code / Codex</strong></summary>

These servers use the Python environment installed in [Quick Start](#quick-start). Add only the servers you need. In your presentation task folder, export the workspace and the keys for your chosen services before launching the host. Leave both search keys unset for the keyless Parallel route:

```bash
export WORKSPACE="$PWD"
export SEARCH_PROVIDER=auto
export MINERU_API_KEY="<your-mineru-api-key>"
```

Update `WORKSPACE` when switching task folders. These MCP servers read their own environment; putting their keys only in the skill's `.env` does not configure them.

**Claude Code:** merge the following into the task folder's `.mcp.json`. Replace the Python paths with the absolute path to your skill's interpreter. Claude Code expands the `${...}` environment references:

```json
{
  "mcpServers": {
    "pptagent-docs": {
      "type": "stdio",
      "command": "/absolute/path/to/PPTAgent/skills/pptagent/.venv/bin/python",
      "args": ["-m", "deeppresenter.tools.any2markdown"],
      "env": {
        "WORKSPACE": "${WORKSPACE}",
        "MINERU_API_KEY": "${MINERU_API_KEY}"
      }
    },
    "pptagent-search": {
      "type": "stdio",
      "command": "/absolute/path/to/PPTAgent/skills/pptagent/.venv/bin/python",
      "args": ["/absolute/path/to/PPTAgent/skills/pptagent/scripts/search_mcp.py"],
      "env": {
        "WORKSPACE": "${WORKSPACE}",
        "SEARCH_PROVIDER": "${SEARCH_PROVIDER}",
        "SERPAPI_KEY": "${SERPAPI_KEY}",
        "TAVILY_API_KEY": "${TAVILY_API_KEY}"
      }
    }
  }
}
```

**Codex:** add these server tables to `~/.codex/config.toml`, replacing the Python paths. `env_vars` forwards values from the environment in which you launch Codex:

```toml
[mcp_servers.pptagent-docs]
command = "/absolute/path/to/PPTAgent/skills/pptagent/.venv/bin/python"
args = ["-m", "deeppresenter.tools.any2markdown"]
env_vars = ["WORKSPACE", "MINERU_API_KEY"]
startup_timeout_sec = 30
tool_timeout_sec = 1800

[mcp_servers.pptagent-search]
command = "/absolute/path/to/PPTAgent/skills/pptagent/.venv/bin/python"
args = ["/absolute/path/to/PPTAgent/skills/pptagent/scripts/search_mcp.py"]
env_vars = ["WORKSPACE", "SEARCH_PROVIDER", "SERPAPI_KEY", "TAVILY_API_KEY"]
startup_timeout_sec = 30
tool_timeout_sec = 120
```

For self-hosted MinerU, replace its key name in both the exports and the MCP configuration with `MINERU_API_URL`. The Parallel path needs no Parallel API key. Parallel receives each query and the MCP session ID for the running server. The outbound `User-Agent` includes the stable `PPTAgent` token for aggregate MCP usage measurement; it contains no user or installation identifier. For large PDFs in Claude Code, you can extend the tool timeout before launch with `export MCP_TOOL_TIMEOUT=1800000` (milliseconds).

Start a new host session and check that the tools appear in `/mcp`. Confirm document conversion on a small file or search on a simple query before using a large source set. See the [Claude Code MCP guide](https://code.claude.com/docs/en/mcp) and [Codex MCP guide](https://developers.openai.com/codex/mcp/) for host configuration details.

</details>

### Delivery checks

Strict delivery is the default: the deck must pass review and match the current sources. If the user explicitly accepts an incomplete draft, `delivery.mode: best-effort` permits delivery with the failed checks disclosed. Source changes still require a fresh build.

## More Details 📖

- [Skill instructions](SKILL.md): the workflow followed by your host agent.
- [Task and source contract](references/task-contract.md): workspace layout and authoring guidance.
- [Configuration example](config.example.yaml): available settings.
- [PPTAgent project](../../README.md): current releases, installation, and project history.

<details>
<summary>Installation and existing task notes</summary>

The full skill is this `skills/pptagent/` directory. Python and Node dependencies are declared locally; the installer uses `npm ci`. Pass `--skip-runtime` only when Node dependencies have already been installed.

Existing tasks created with the earlier standalone scripts need fresh renders, reviews, and a build to establish the current evidence format. Use `task.json` for the page count, aspect ratio, and language, and the CLI's `scaffold` command for starter slides. Run `scripts/pptagent.py --help` with the skill's Python interpreter to inspect the available commands.

</details>

---

<p align="center">
  Part of <a href="../../README.md">PPTAgent</a> · <a href="LICENSE">MIT License</a>
</p>
