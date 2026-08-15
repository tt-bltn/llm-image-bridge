#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM 图像识别桥接(DeepSeek/GLM 等纯文本模型通用)

调用任意 OpenAI 兼容协议的视觉模型识别图片,输出文字描述到 stdout。
内置多个服务商预设(千问/智谱/硅基流动/OpenAI/Gemini/OpenRouter),
选择一个预设后只需填入对应 API Key 即可使用;也可以完全自定义
BaseURL + 模型名称接入任何 OpenAI 兼容的视觉服务。

用法:
  python3 recognize_image.py <图片路径> [--provider dashscope] [--prompt "..."]
  python3 recognize_image.py --list-providers

配置读取优先级(每项独立):
  1. 命令行参数(--api-key / --base-url / --model / --provider)
  2. 环境变量(VISION_API_KEY / VISION_BASE_URL / VISION_MODEL / VISION_PROVIDER,
     以及各预设专属环境变量如 DASHSCOPE_API_KEY、OPENAI_API_KEY 等)
  3. 配置文件 config.json(本 skill 目录下)

仅使用标准库,无第三方依赖。
"""
import argparse
import base64
import json
import mimetypes
import os
import sys
import urllib.request
import urllib.error

DEFAULT_PROMPT = "请详细描述这张图片的内容,包括文字、物体、场景、颜色、布局等。"
DEFAULT_PROVIDER = "dashscope"

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_FILE = os.path.join(SKILL_DIR, "config.json")

# ---------------------------------------------------------------------------
# 内置服务商预设:均为 OpenAI 兼容协议,选定后只需填入对应 API Key。
# base_url 可以带或不带 /chat/completions 后缀,脚本会自动归一化。
# 模型名为各家的常用视觉模型,可在 config.json 或 --model 中覆盖。
# (模型名可能随官方更新,以各服务商文档为准)
# ---------------------------------------------------------------------------
PROVIDERS = {
    "dashscope": {
        "name": "阿里云千问 DashScope(Qwen3-VL / Qwen3.7 原生视觉系列)",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen3-vl-plus",
        "env_key": "DASHSCOPE_API_KEY",
        "alt_models": ["qwen3-vl-flash", "qwen3.7-plus", "qwen-vl-max"],
        "console": "https://dashscope.console.aliyun.com/apiKey",
    },
    "zhipu": {
        "name": "智谱 BigModel(GLM-4.6V / GLM-5V 视觉系列)",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "model": "glm-4.6v",
        "env_key": "ZHIPU_API_KEY",
        "alt_models": ["glm-4.6v-flash", "glm-5v-turbo"],
        "console": "https://open.bigmodel.cn/usercenter/apikeys",
    },
    "siliconflow": {
        "name": "硅基流动 SiliconFlow(托管 Qwen3-VL 等开源视觉模型)",
        "base_url": "https://api.siliconflow.cn/v1",
        "model": "Qwen/Qwen3-VL-30B-A3B-Instruct",
        "env_key": "SILICONFLOW_API_KEY",
        "alt_models": ["Qwen/Qwen3-VL-8B-Instruct", "Qwen/Qwen2.5-VL-72B-Instruct"],
        "console": "https://cloud.siliconflow.cn/account/ak",
    },
    "openai": {
        "name": "OpenAI(GPT-5.5 系列,原生多模态)",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-5.5",
        "env_key": "OPENAI_API_KEY",
        "alt_models": ["gpt-5.5-instant", "gpt-4o"],
        "console": "https://platform.openai.com/api-keys",
    },
    "gemini": {
        "name": "Google Gemini(OpenAI 兼容端点)",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "model": "gemini-3-flash",
        "env_key": "GEMINI_API_KEY",
        "alt_models": ["gemini-3.5-flash", "gemini-3-pro"],
        "console": "https://aistudio.google.com/apikey",
    },
    "openrouter": {
        "name": "OpenRouter(聚合多家视觉模型)",
        "base_url": "https://openrouter.ai/api/v1",
        "model": "z-ai/glm-4.6v",
        "env_key": "OPENROUTER_API_KEY",
        "alt_models": ["qwen/qwen3-vl-30b-a3b-instruct", "google/gemini-3-flash", "openai/gpt-5.5"],
        "console": "https://openrouter.ai/keys",
    },
}


def load_config() -> dict:
    """读取 config.json,损坏时打印警告并返回空配置。"""
    try:
        if os.path.isfile(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:  # 配置文件损坏不阻断,交给用户后续排查
        print(f"[config] 读取配置文件失败: {e}", file=sys.stderr)
    return {}


def resolve_settings(args) -> dict:
    """按优先级解析 provider / api_key / base_url / model。"""
    config = load_config()

    # 兼容旧版配置格式 {"api_key": "sk-xxx"}:视为 dashscope 的 key
    legacy_key = config.get("api_key", "")
    providers_cfg = config.get("providers", {})
    if legacy_key and "dashscope" not in providers_cfg:
        providers_cfg.setdefault("dashscope", {})["api_key"] = str(legacy_key).strip()

    # 1) provider: CLI > 环境变量 > config.active_provider > 默认
    provider = (
        args.provider
        or os.environ.get("VISION_PROVIDER", "").strip()
        or str(config.get("active_provider", "")).strip()
        or DEFAULT_PROVIDER
    )
    preset = PROVIDERS.get(provider, {})
    provider_cfg = providers_cfg.get(provider, {})

    def pick(cli_val, env_names, cfg_val, preset_val):
        if cli_val and str(cli_val).strip():
            return str(cli_val).strip()
        for name in env_names:
            v = os.environ.get(name, "")
            if v and v.strip():
                return v.strip()
        if cfg_val and str(cfg_val).strip():
            return str(cfg_val).strip()
        return preset_val

    env_key_names = ["VISION_API_KEY"] + ([preset["env_key"]] if preset.get("env_key") else [])
    api_key = pick(args.api_key, env_key_names, provider_cfg.get("api_key"), None)
    base_url = pick(args.base_url, ["VISION_BASE_URL"], provider_cfg.get("base_url"),
                    preset.get("base_url"))
    model = pick(args.model, ["VISION_MODEL", "QWEN_VL_MODEL"], provider_cfg.get("model"),
                 preset.get("model"))

    return {
        "provider": provider,
        "preset": preset,
        "api_key": api_key,
        "base_url": base_url,
        "model": model,
    }


def normalize_endpoint(base_url: str) -> str:
    """把 base_url 归一化为 chat/completions 完整端点。"""
    url = base_url.rstrip("/")
    if not url.endswith("/chat/completions"):
        url += "/chat/completions"
    return url


def detect_mime(path: str) -> str:
    """根据文件扩展名推断 MIME 类型。"""
    mime, _ = mimetypes.guess_type(path)
    if mime and mime.startswith("image/"):
        return mime
    ext = os.path.splitext(path)[1].lower()
    ext_map = {
        ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".webp": "image/webp", ".gif": "image/gif", ".bmp": "image/bmp",
    }
    return ext_map.get(ext, "image/png")


def list_providers():
    """打印内置预设列表。"""
    print("内置视觉服务商预设(均为 OpenAI 兼容协议,选其一填入 API Key 即可):\n")
    for key, p in PROVIDERS.items():
        default_mark = " [默认]" if key == DEFAULT_PROVIDER else ""
        print(f"  --provider {key}{default_mark}")
        print(f"      名称:     {p['name']}")
        print(f"      BaseURL:  {p['base_url']}")
        print(f"      默认模型: {p['model']}  (可选: {', '.join(p['alt_models'])})")
        print(f"      环境变量: {p['env_key']}")
        print(f"      申请 Key: {p['console']}")
        print()
    print("其他 OpenAI 兼容服务:在 config.json 的 providers 中添加自定义条目,")
    print("或使用 --base-url / --model / --api-key 直接指定。")


def recognize(image_path: str, prompt: str, settings: dict) -> str:
    if not os.path.isfile(image_path):
        raise RuntimeError(f"图片文件不存在: {image_path}")
    if os.path.getsize(image_path) == 0:
        raise RuntimeError(f"图片文件为空: {image_path}")

    if not settings["api_key"]:
        raise RuntimeError(
            f"未配置服务商 '{settings['provider']}' 的 API Key。可通过以下任一方式配置:\n"
            f"  1) 环境变量 {settings['preset'].get('env_key', 'VISION_API_KEY')}\n"
            f"  2) {CONFIG_FILE} 的 providers.{settings['provider']}.api_key\n"
            f"  3) 命令行参数 --api-key\n"
            f"运行 --list-providers 查看可用服务商与申请入口。"
        )
    if not settings["base_url"]:
        raise RuntimeError(
            f"服务商 '{settings['provider']}' 未配置 BaseURL(非内置预设时必须提供)。"
            "请通过 --base-url、环境变量 VISION_BASE_URL 或 config.json 配置,"
            "或运行 --list-providers 查看内置预设。"
        )
    if not settings["model"]:
        raise RuntimeError(
            f"服务商 '{settings['provider']}' 未配置模型名称。"
            "请通过 --model、环境变量 VISION_MODEL 或 config.json 配置。"
        )

    with open(image_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode("utf-8")
    mime = detect_mime(image_path)

    body = {
        "model": settings["model"],
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{img_b64}"}},
                {"type": "text", "text": prompt},
            ],
        }],
    }

    endpoint = normalize_endpoint(settings["base_url"])
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings['api_key']}",
        },
        method="POST",
    )
    provider_name = settings["preset"].get("name", settings["provider"])
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"{provider_name} 接口返回 HTTP {e.code}: {detail}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"网络请求失败({endpoint}): {e.reason}")

    if "error" in result:
        raise RuntimeError(f"{provider_name} 返回错误: {json.dumps(result['error'], ensure_ascii=False)}")

    try:
        return result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise RuntimeError(f"响应解析失败: {json.dumps(result, ensure_ascii=False)[:500]}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="调用 OpenAI 兼容协议的视觉模型识别图片(纯文本模型的视觉桥接)")
    parser.add_argument("image", nargs="?", help="图片路径")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT, help="识别提示词")
    parser.add_argument("--provider", default=None,
                        help="服务商预设名(--list-providers 查看),默认 dashscope")
    parser.add_argument("--base-url", default=None,
                        help="API BaseURL(OpenAI 兼容),自定义服务商时使用")
    parser.add_argument("--model", default=None, help="视觉模型名称")
    parser.add_argument("--api-key", default=None, help="API Key(不推荐,优先用环境变量或 config.json)")
    parser.add_argument("--list-providers", action="store_true", help="列出内置服务商预设后退出")
    args = parser.parse_args()

    if args.list_providers:
        list_providers()
        return 0
    if not args.image:
        parser.error("缺少图片路径参数 image")

    try:
        settings = resolve_settings(args)
        text = recognize(args.image, args.prompt, settings)
    except RuntimeError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1

    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
