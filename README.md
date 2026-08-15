# llm-image-bridge

中文文档 | [English](README_EN.md)

> AI Agent Skill:让 DeepSeek / GLM 等纯文本模型"看见"图片 —— 通过任意 OpenAI 兼容协议的视觉模型做"图片 → 文字描述"桥接,内置千问 Qwen3-VL、智谱 GLM-4.6V、GPT-5.5、Gemini 3 等预设,填入 API Key 即可使用。适用于 Claude Code、Codex 等任意支持 Skills 或能执行脚本的 AI Agent。

## 背景

在 AI 编程 Agent(Claude Code、Codex、OpenCode 等)中使用**不具备多模态视觉能力**的模型时(如 `deepseek-v4-pro`、`deepseek-v4-flash`、`glm-5.3`、`glm-5.2` 等),用户发送截图、粘贴图片或要求"看这张图"时,模型无法直接理解图片像素。

本 Skill 提供一个桥接方案:自动调用一个 **OpenAI 兼容协议的视觉模型**(可自由切换服务商)识别图片,将图片内容转为文字描述,再作为上下文交给当前模型回答 —— 从而让纯文本模型获得图片理解能力。

```
用户图片 ──► 视觉模型(千问/智谱/GPT/Gemini/自定义)识别 ──► 文字描述 ──► 当前模型(DeepSeek/GLM)基于描述回答
```

## 触发场景

当以下条件**同时满足**时,Agent 会自动使用本 Skill:

1. 当前模型不具备图像视觉能力(DeepSeek 系列、GLM 5.x 纯文本版等)
2. 用户提供了图片输入:本地图片路径、截图、粘贴的图片,或要求"看这张图 / 识别图片 / 分析图片 / 截图里有什么"

> 带 `V` 后缀的视觉模型(如 `glm-4.6v`)、Qwen-VL 系列、Claude/GPT 多模态版本本身就能看图,不会触发本桥接。

## 安装

### 方式一:让 Agent 帮你装(推荐,一句话搞定)

不用记任何命令——把仓库地址发给你的 AI Agent(Claude Code、Codex、OpenCode 等),说一句:

> **帮我安装这个 skill:https://github.com/tt-bltn/llm-image-bridge**

Agent 会自动完成 clone、复制到 skills 目录的全过程。装完后再补一句:

> **帮我配置一下视觉服务商的 API Key**

Agent 会列出内置服务商(千问/智谱/OpenAI/Gemini 等)。选择一个后,按提示通过配置文件或环境变量提供 Key 即可。

**验证是否装好**:随便发一张截图,说"**看这张图**"——纯文本模型能描述出图片内容,就说明桥接生效了。

### 完整安装与使用样例

下面的实操截图演示了完整流程:

1. 把仓库地址发给 Agent,让它安装本 Skill
2. 让 Agent 配置视觉服务商,并选择 `dashscope`(千问)
3. 配置 API Key 后生成测试图,验证图片识别链路
4. 验证通过后,在纯文本模型的对话中直接粘贴图片或说"看这张图"即可

![Agent 安装、配置并验证 llm-image-bridge 的完整样例](assets/agent-installation-and-usage-example.jpeg)

> 截图中的 API Key 已隐藏。实际使用时请优先通过 `config.json` 或环境变量配置 Key,不要把真实 Key 留在对话记录、终端截图或 Git 仓库中。

### 方式二:手动安装

<details>
<summary>Claude Code(点击展开)</summary>

```bash
git clone https://github.com/tt-bltn/llm-image-bridge.git
cp -r llm-image-bridge/llm-image-bridge ~/.claude/skills/llm-image-bridge
```

安装后即可通过 `/llm-image-bridge` 或自然语言("看这张图")触发。

</details>

<details>
<summary>Codex / 其他 Agent(点击展开)</summary>

本 Skill 的核心是一个**纯标准库 Python 脚本**,不依赖任何特定 Agent:

- 支持 Skills 目录约定的 Agent(Codex 等):把 `llm-image-bridge/` 子目录放到对应的 skills 目录(如 `~/.codex/skills/llm-image-bridge`),并参考 `SKILL.md` 中的触发条件
- 不支持 Skills 的 Agent:直接让 Agent 调用脚本即可,效果相同:

```bash
python3 /path/to/llm-image-bridge/scripts/recognize_image.py <图片路径> [--prompt "..."]
```

</details>

## 配置(选择视觉服务商)

脚本支持**任何 OpenAI 兼容协议**的视觉服务。内置多个预设,查看完整列表:

```bash
python3 ~/.claude/skills/llm-image-bridge/scripts/recognize_image.py --list-providers
```

### 内置预设

| `--provider` | 服务商 | 默认模型 | 环境变量 | 申请 Key |
|---|---|---|---|---|
| `dashscope`(默认) | 阿里云千问 DashScope | `qwen3-vl-plus` | `DASHSCOPE_API_KEY` | [控制台](https://dashscope.console.aliyun.com/apiKey) |
| `zhipu` | 智谱 BigModel | `glm-4.6v` | `ZHIPU_API_KEY` | [控制台](https://open.bigmodel.cn/usercenter/apikeys) |
| `siliconflow` | 硅基流动(开源视觉模型托管) | `Qwen/Qwen3-VL-30B-A3B-Instruct` | `SILICONFLOW_API_KEY` | [控制台](https://cloud.siliconflow.cn/account/ak) |
| `openai` | OpenAI | `gpt-5.5` | `OPENAI_API_KEY` | [控制台](https://platform.openai.com/api-keys) |
| `gemini` | Google Gemini(OpenAI 兼容端点) | `gemini-3-flash` | `GEMINI_API_KEY` | [AI Studio](https://aistudio.google.com/apikey) |
| `openrouter` | OpenRouter(聚合平台) | `z-ai/glm-4.6v` | `OPENROUTER_API_KEY` | [控制台](https://openrouter.ai/keys) |

> 预设中的模型名为 2026-08 查询的各家最新视觉模型,可能随官方更新,以服务商文档为准;均可在配置中覆盖(`--list-providers` 可查看每个预设的可选模型)。

### 配置文件

从模板创建:

```bash
cp llm-image-bridge/config.json.example ~/.claude/skills/llm-image-bridge/config.json
# 编辑 config.json,填入对应服务商的 API Key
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

- **内置预设只需填 `api_key`**,BaseURL 和模型已内置
- **自定义服务商**:添加带 `base_url` + `model` + `api_key` 的条目,设 `"active_provider": "custom"` 即可
- 每项配置的优先级:命令行参数 > 环境变量 > config.json

> ⚠️ **安全提示**:`config.json` 是明文存放 Key,已加入 `.gitignore`,请勿提交到任何仓库,也不要复制到会被提交的目录。

## 手动使用

脚本可独立于 Skill 直接调用(仅依赖 Python 3 标准库,无第三方依赖):

```bash
# 通用识别(使用 config 中的 active_provider)
python3 ~/.claude/skills/llm-image-bridge/scripts/recognize_image.py /path/to/screenshot.png

# 带针对性提问
python3 ~/.claude/skills/llm-image-bridge/scripts/recognize_image.py /path/to/img.jpg \
  --prompt "截图里报了什么错误?请逐字读出错误文案"

# 临时切换服务商
python3 ~/.claude/skills/llm-image-bridge/scripts/recognize_image.py /path/to/img.jpg --provider zhipu

# 完全自定义服务商(无需写配置文件)
python3 ~/.claude/skills/llm-image-bridge/scripts/recognize_image.py /path/to/img.jpg \
  --provider custom --base-url https://your-endpoint/v1 --model your-vision-model
```

### 参数

| 参数 | 说明 | 默认 |
|------|------|------|
| `image`(位置参数) | 图片路径(必填),支持 png/jpg/jpeg/webp/gif/bmp | — |
| `--prompt` | 识别提示词 | "请详细描述这张图片的内容,包括文字、物体、场景、颜色、布局等。" |
| `--provider` | 服务商预设名 | `VISION_PROVIDER` 环境变量 → config `active_provider` → `dashscope` |
| `--base-url` | API BaseURL(OpenAI 兼容) | 所选预设的内置值 |
| `--model` | 视觉模型名称 | 所选预设的内置值 |
| `--api-key` | API Key | 环境变量或 config.json(推荐,避免明文进 shell 历史) |
| `--list-providers` | 列出内置服务商预设后退出 | — |

识别结果输出到 stdout,错误信息输出到 stderr(配置缺失/网络失败/图片无法读取等)。

## 项目结构

仓库根目录是"给人看的项目门面",`llm-image-bridge/` 子目录是可直接安装的 skill 本体(参考 anthropics/skills 的目录约定):

```
llm-image-bridge/                 # ← GitHub 仓库根
├── README.md                     # 项目说明(本文件)
├── README_EN.md                  # English documentation
├── assets/
│   └── agent-installation-and-usage-example.jpeg  # 安装与使用样例
├── LICENSE                       # MIT
├── .gitignore                    # 排除 config.json(明文 Key)
└── llm-image-bridge/             # ← Skill 本体,整个复制到 ~/.claude/skills/ 即可
    ├── SKILL.md                  # Agent Skill 定义(触发条件、使用步骤、降级策略)
    ├── config.json.example       # 配置模板(多服务商)
    └── scripts/
        └── recognize_image.py    # 图片识别脚本(纯标准库,OpenAI 兼容协议)
```

## 边界与降级

- 当前模型本身具备视觉能力 → 不触发本 Skill,直接看图
- 图片路径不存在/无法读取 → 脚本报错,请确认路径
- API Key 未配置 → 脚本明确提示配置方式并列出可用服务商,**不会编造识别结果**
- 网络/接口失败 → 报告错误信息与请求的端点,建议重试或检查 Key/BaseURL
- 远程 URL 图片 → 先下载到本地再识别
- 本 Skill 只做"图片 → 文字"桥接,不改变当前模型身份或对话流程

## License

[MIT](LICENSE)
