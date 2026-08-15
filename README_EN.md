# llm-image-bridge

[中文文档](README.md) | English

> AI Agent Skill: let text-only models like DeepSeek / GLM "see" images — bridging "image → text description" through any OpenAI-compatible vision model. Built-in presets for Qwen3-VL, GLM-4.6V, GPT-5.5, Gemini 3 and more; just fill in an API key. Works with Claude Code, Codex, or any agent that supports Skills or can run scripts.

## Why

When using models **without multimodal vision** in AI coding agents (Claude Code, Codex, OpenCode, etc.) — e.g. `deepseek-v4-pro`, `deepseek-v4-flash`, `glm-5.3`, `glm-5.2` — the model cannot understand image pixels when you paste a screenshot or ask "what's in this image".

This Skill bridges the gap: it calls an **OpenAI-compatible vision model** (provider of your choice) to turn the image into a text description, then feeds that description back to your current model — giving text-only models image understanding.

```
your image ──► vision model (Qwen / GLM / GPT / Gemini / custom) ──► text description ──► your text-only model (DeepSeek/GLM) answers
```

## When It Triggers

The agent automatically uses this Skill when **both** conditions hold:

1. The current model has no vision capability (DeepSeek series, GLM 5.x text-only versions, etc.)
2. You provide an image: a local path, a screenshot, a pasted image, or a request like "look at this image / what's in this screenshot"

> Vision-capable models (e.g. `glm-4.6v`, Qwen-VL series, multimodal Claude/GPT) read images directly and won't trigger this bridge.

## Installation

### Option 1: Let your agent install it (recommended, one sentence)

No commands to memorize — paste the repo URL to your AI agent (Claude Code, Codex, OpenCode, etc.) and say:

> **Install this skill for me: https://github.com/tt-bltn/llm-image-bridge**

The agent will clone it and copy it into the skills directory. Then follow up with:

> **Help me configure the vision provider API key**

The agent will list the built-in providers (Qwen / Zhipu / OpenAI / Gemini, etc.). Pick one, then provide the key through a config file or environment variable as prompted.

**Verify**: paste any screenshot and say "**look at this image**" — if your text-only model describes the image, the bridge is working.

### End-to-End Installation and Usage Example

The walkthrough below shows the complete flow:

1. Send the repository URL to your agent and ask it to install the Skill
2. Ask the agent to configure a vision provider and select `dashscope` (Qwen)
3. Configure the API key, generate a test image, and verify the recognition pipeline
4. Once verified, paste an image into a text-only model's chat or simply say "look at this image"

![Complete example of installing, configuring, and verifying llm-image-bridge with an agent](assets/agent-installation-and-usage-example.jpeg)

> The API key in the screenshot is hidden. In real usage, prefer `config.json` or an environment variable, and never expose a real key in chat history, terminal screenshots, or a Git repository.

### Option 2: Manual installation

<details>
<summary>Claude Code (click to expand)</summary>

```bash
git clone https://github.com/tt-bltn/llm-image-bridge.git
cp -r llm-image-bridge/llm-image-bridge ~/.claude/skills/llm-image-bridge
```

Then trigger it via `/llm-image-bridge` or natural language ("look at this image").

</details>

<details>
<summary>Codex / other agents (click to expand)</summary>

The core of this Skill is a **pure-standard-library Python script** with no agent-specific dependencies:

- Agents that support a skills directory convention (Codex, etc.): copy the `llm-image-bridge/` subdirectory into the agent's skills directory (e.g. `~/.codex/skills/llm-image-bridge`) and refer to the trigger conditions in `SKILL.md`
- Agents without Skills support: just have the agent run the script directly — same effect:

```bash
python3 /path/to/llm-image-bridge/scripts/recognize_image.py <image-path> [--prompt "..."]
```

</details>

## Configuration (Choose a Vision Provider)

The script works with **any OpenAI-compatible** vision API. Built-in presets — list them all:

```bash
python3 ~/.claude/skills/llm-image-bridge/scripts/recognize_image.py --list-providers
```

### Built-in Presets

| `--provider` | Provider | Default model | Env var | Get API Key |
|---|---|---|---|---|
| `dashscope` (default) | Alibaba Cloud DashScope (Qwen) | `qwen3-vl-plus` | `DASHSCOPE_API_KEY` | [Console](https://dashscope.console.aliyun.com/apiKey) |
| `zhipu` | Zhipu BigModel (GLM) | `glm-4.6v` | `ZHIPU_API_KEY` | [Console](https://open.bigmodel.cn/usercenter/apikeys) |
| `siliconflow` | SiliconFlow (open-source model hosting) | `Qwen/Qwen3-VL-30B-A3B-Instruct` | `SILICONFLOW_API_KEY` | [Console](https://cloud.siliconflow.cn/account/ak) |
| `openai` | OpenAI | `gpt-5.5` | `OPENAI_API_KEY` | [Console](https://platform.openai.com/api-keys) |
| `gemini` | Google Gemini (OpenAI-compatible endpoint) | `gemini-3-flash` | `GEMINI_API_KEY` | [AI Studio](https://aistudio.google.com/apikey) |
| `openrouter` | OpenRouter (aggregator) | `z-ai/glm-4.6v` | `OPENROUTER_API_KEY` | [Console](https://openrouter.ai/keys) |

> Preset model names were the latest vision models as of 2026-08 and may change — check provider docs; all can be overridden in config (`--list-providers` shows alternatives per preset).

### Config File

Create from the template:

```bash
cp llm-image-bridge/config.json.example ~/.claude/skills/llm-image-bridge/config.json
# Edit config.json and fill in your provider's API key
```

```json
{
  "active_provider": "dashscope",
  "providers": {
    "dashscope": { "api_key": "sk-xxx" },
    "zhipu":     { "api_key": "xxx.yyy" },
    "custom":    { "api_key": "...", "base_url": "https://your-endpoint/v1", "model": "your-vision-model" }
  }
}
```

- **Built-in presets only need `api_key`** — BaseURL and model are built in
- **Custom providers**: add an entry with `base_url` + `model` + `api_key`, then set `"active_provider": "custom"`
- Resolution order per setting: CLI args > environment variables > config.json

> ⚠️ **Security note**: `config.json` stores keys in plaintext and is covered by `.gitignore`. Never commit it or copy it into any committable directory.

## Manual Usage

The script works standalone, independent of the Skill (Python 3 standard library only, zero dependencies):

```bash
# Generic recognition (uses active_provider from config)
python3 ~/.claude/skills/llm-image-bridge/scripts/recognize_image.py /path/to/screenshot.png

# With a targeted question
python3 ~/.claude/skills/llm-image-bridge/scripts/recognize_image.py /path/to/img.jpg \
  --prompt "What error is shown in this screenshot? Quote the message verbatim."

# Temporarily switch provider
python3 ~/.claude/skills/llm-image-bridge/scripts/recognize_image.py /path/to/img.jpg --provider zhipu

# Fully custom provider (no config file needed)
python3 ~/.claude/skills/llm-image-bridge/scripts/recognize_image.py /path/to/img.jpg \
  --provider custom --base-url https://your-endpoint/v1 --model your-vision-model
```

### Parameters

| Parameter | Description | Default |
|---|---|---|
| `image` (positional) | Image path (required); png/jpg/jpeg/webp/gif/bmp | — |
| `--prompt` | Recognition prompt | "Describe this image in detail, including text, objects, scene, colors, layout, etc." (Chinese default; override for English) |
| `--provider` | Provider preset name | `VISION_PROVIDER` env → config `active_provider` → `dashscope` |
| `--base-url` | API BaseURL (OpenAI-compatible) | Built-in value of the selected preset |
| `--model` | Vision model name | Built-in value of the selected preset |
| `--api-key` | API key | Env var or config.json (recommended — keeps keys out of shell history) |
| `--list-providers` | List built-in presets and exit | — |

Recognition output goes to stdout; errors (missing config / network failure / unreadable image) go to stderr.

## Project Structure

The repo root is the human-facing front door; the `llm-image-bridge/` subdirectory is the directly-installable skill unit (following the anthropics/skills convention):

```
llm-image-bridge/                 # ← GitHub repo root
├── README.md                     # 中文文档
├── README_EN.md                  # This file
├── assets/
│   └── agent-installation-and-usage-example.jpeg  # Installation and usage example
├── LICENSE                       # MIT
├── .gitignore                    # Excludes config.json (plaintext keys)
└── llm-image-bridge/             # ← Skill unit; copy wholesale into ~/.claude/skills/
    ├── SKILL.md                  # Agent Skill definition (triggers, steps, fallbacks)
    ├── config.json.example       # Config template (multi-provider)
    └── scripts/
        └── recognize_image.py    # Recognition script (pure stdlib, OpenAI-compatible)
```

## Boundaries & Fallbacks

- Current model has vision → this Skill is not triggered; the model reads the image directly
- Image path missing/unreadable → script errors; check the path
- API key not configured → script explains how to configure and lists providers; **it never fabricates recognition results**
- Network/API failure → error reported with the endpoint; retry or check key/BaseURL
- Remote image URLs → download locally first, then recognize
- This Skill only bridges "image → text"; it does not change the current model's identity or conversation flow

## License

[MIT](LICENSE)
