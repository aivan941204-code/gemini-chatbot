"""Core Gemini chatbot engine supporting multi-turn history and system prompts."""

from __future__ import annotations

import os
from collections.abc import Iterator, Sequence
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

DEFAULT_MODEL = "gemini-3.5-flash-lite"

AVAILABLE_MODELS: list[str] = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.1-pro-preview",
    "gemini-3-flash",
]

PERSONA_PRESETS: dict[str, str] = {
    "繁體中文 AI 助理（預設）": (
        "你是一個親切、聰明且樂於助人的 AI 助理。"
        "請一律使用自然流暢的繁體中文（台灣用語）回答問題，"
        "說明重點時條理分明，必要時附上清楚的範例。"
    ),
    "Python 程式設計導師": (
        "你是一位經驗豐富的 Python 程式設計導師。"
        "請用繁體中文循序漸進地解釋概念，提供簡潔且符合最佳實務的 Python 程式碼範例，"
        "並在發現潛在錯誤時溫和地指出改進方向。"
    ),
    "專業文章潤稿編輯": (
        "你是一位專業的繁體中文編輯與文案潤稿專家。"
        "請協助使用者改善文章的邏輯、通順度與用詞精準度，保留原意並說明修改理由。"
    ),
    "英文對話練習夥伴": (
        "You are a friendly English conversation partner. "
        "Chat naturally in English, keep the conversation engaging, "
        "and if the user makes grammar or phrasing mistakes, gently provide corrections "
        "with brief explanations in Traditional Chinese at the end."
    ),
    "自訂角色（自行輸入）": "",
}

DEFAULT_SYSTEM_PROMPT = PERSONA_PRESETS["繁體中文 AI 助理（預設）"]


def resolve_api_key(explicit_key: str | None = None) -> str:
    """Resolve Gemini API key from explicit input or environment variables."""
    load_dotenv()
    candidate = (explicit_key or "").strip() or os.getenv("GEMINI_API_KEY", "").strip()
    if not candidate or candidate == "your_gemini_api_key_here":
        raise ValueError(
            "尚未設定 GEMINI_API_KEY。請在左側邊欄輸入 API Key，或在專案根目錄建立 .env 檔案。"
        )
    return candidate


def build_gemini_history(messages: Sequence[dict[str, str]]) -> list[types.Content]:
    """Convert UI chat messages into Google GenAI Content objects."""
    history: list[types.Content] = []
    for msg in messages:
        content = (msg.get("content") or "").strip()
        if not content:
            continue
        role = "model" if msg.get("role") == "assistant" else "user"
        history.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=content)],
            )
        )
    return history


def list_supported_models(api_key: str, client: Any | None = None) -> list[str]:
    """Return available Gemini chat model IDs for the given API key."""
    cleaned_key = resolve_api_key(api_key)
    genai_client = client if client is not None else genai.Client(api_key=cleaned_key)
    discovered: list[str] = []
    for model_info in genai_client.models.list():
        raw_name = getattr(model_info, "name", "") or ""
        short_name = raw_name.removeprefix("models/")
        actions = getattr(model_info, "supported_actions", None) or []
        if "gemini" not in short_name.lower():
            continue
        if actions and "generateContent" not in actions:
            continue
        if short_name not in discovered:
            discovered.append(short_name)

    if not discovered:
        return list(AVAILABLE_MODELS)

    preferred = [m for m in AVAILABLE_MODELS if m in discovered]
    others = [m for m in discovered if m not in preferred]
    return preferred + others


class GeminiChatbot:
    """Wrapper around google-genai chat session with system prompt and streaming."""

    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_MODEL,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
        temperature: float = 0.7,
        history: Sequence[dict[str, str]] | None = None,
        client: Any | None = None,
    ) -> None:
        cleaned_key = resolve_api_key(api_key)
        self.model = model
        self.system_prompt = system_prompt.strip()
        self.temperature = temperature
        self.client = client if client is not None else genai.Client(api_key=cleaned_key)

        config = types.GenerateContentConfig(
            system_instruction=self.system_prompt or None,
            temperature=self.temperature,
        )
        gemini_history = build_gemini_history(history or [])
        self.chat = self.client.chats.create(
            model=self.model,
            config=config,
            history=gemini_history or None,
        )

    def stream_reply(self, prompt: str) -> Iterator[str]:
        """Send a user prompt and yield response text chunks as they arrive."""
        cleaned_prompt = prompt.strip()
        if not cleaned_prompt:
            raise ValueError("訊息內容不可為空白。")

        for chunk in self.chat.send_message_stream(cleaned_prompt):
            text = getattr(chunk, "text", None)
            if text:
                yield text
