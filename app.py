"""Streamlit web interface for the Gemini multi-turn chatbot."""

from __future__ import annotations

import os

import streamlit as st
from dotenv import load_dotenv

from chatbot import (
    AVAILABLE_MODELS,
    DEFAULT_MODEL,
    DEFAULT_SYSTEM_PROMPT,
    PERSONA_PRESETS,
    GeminiChatbot,
    list_supported_models,
    resolve_api_key,
)

load_dotenv()

st.set_page_config(
    page_title="Gemini 聊天對話機器人",
    page_icon="💬",
    layout="centered",
)


def _init_session_state() -> None:
    """Initialize Streamlit session state defaults."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "persona_name" not in st.session_state:
        st.session_state.persona_name = "繁體中文 AI 助理（預設）"
    if "system_prompt" not in st.session_state:
        st.session_state.system_prompt = DEFAULT_SYSTEM_PROMPT
    if "api_key_input" not in st.session_state:
        st.session_state.api_key_input = os.getenv("GEMINI_API_KEY", "")
    if "chatbot_engine" not in st.session_state:
        st.session_state.chatbot_engine = None
    if "chatbot_config" not in st.session_state:
        st.session_state.chatbot_config = None
    if "models_cache_key" not in st.session_state:
        st.session_state.models_cache_key = None
    if "model_options" not in st.session_state:
        st.session_state.model_options = list(AVAILABLE_MODELS)


def _on_persona_change() -> None:
    """Update system prompt when the user selects a preset persona."""
    selected = st.session_state.persona_name
    preset_prompt = PERSONA_PRESETS.get(selected, "")
    if selected != "自訂角色（自行輸入）":
        st.session_state.system_prompt = preset_prompt


def _reset_conversation() -> None:
    """Clear message history and reset the active chat session."""
    st.session_state.messages = []
    st.session_state.chatbot_engine = None
    st.session_state.chatbot_config = None


def _get_or_create_chatbot(
    api_key: str,
    model: str,
    system_prompt: str,
    temperature: float,
) -> GeminiChatbot:
    """Return existing chatbot session or rebuild one preserving prior history."""
    config_signature = (api_key, model, system_prompt.strip(), temperature)
    if (
        st.session_state.chatbot_engine is None
        or st.session_state.chatbot_config != config_signature
    ):
        st.session_state.chatbot_engine = GeminiChatbot(
            api_key=api_key,
            model=model,
            system_prompt=system_prompt,
            temperature=temperature,
            history=st.session_state.messages,
        )
        st.session_state.chatbot_config = config_signature
    return st.session_state.chatbot_engine


def main() -> None:
    """Render the Streamlit chatbot UI and handle user interactions."""
    _init_session_state()

    st.title("💬 Gemini 聊天對話機器人")
    st.caption("支援多輪上下文記憶、即時串流回覆與自訂角色語氣（System Prompt）")

    with st.sidebar:
        st.header("⚙️ 機器人設定")

        api_key_input = st.text_input(
            "Gemini API Key",
            value=st.session_state.api_key_input,
            type="password",
            help="可至 Google AI Studio 申請，或設定於 .env 檔案的 GEMINI_API_KEY。",
        )
        st.session_state.api_key_input = api_key_input

        cleaned_key = api_key_input.strip()
        if cleaned_key and st.session_state.models_cache_key != cleaned_key:
            try:
                st.session_state.model_options = list_supported_models(cleaned_key)
                st.session_state.models_cache_key = cleaned_key
            except Exception:
                st.session_state.model_options = list(AVAILABLE_MODELS)

        model_options = st.session_state.model_options or list(AVAILABLE_MODELS)
        default_index = (
            model_options.index(DEFAULT_MODEL) if DEFAULT_MODEL in model_options else 0
        )
        model = st.selectbox(
            "選擇模型",
            options=model_options,
            index=default_index,
        )

        temperature = st.slider(
            "創意度 (Temperature)",
            min_value=0.0,
            max_value=2.0,
            value=0.7,
            step=0.1,
            help="數值越高回覆越有創意；數值越低回答越穩定精確。",
        )

        st.divider()
        st.subheader("🎭 角色設定 (System Prompt)")

        st.selectbox(
            "角色範本",
            options=list(PERSONA_PRESETS.keys()),
            key="persona_name",
            on_change=_on_persona_change,
        )

        system_prompt = st.text_area(
            "系統提示詞",
            key="system_prompt",
            height=150,
            placeholder="輸入你想賦予機器人的角色、性格、語氣或回答規則...",
        )

        st.divider()
        if st.button("🗑️ 清除對話紀錄", use_container_width=True):
            _reset_conversation()
            st.rerun()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("請輸入訊息..."):
        try:
            resolved_key = resolve_api_key(api_key_input)
        except ValueError as exc:
            st.error(str(exc))
            st.stop()

        with st.chat_message("user"):
            st.markdown(prompt)

        try:
            engine = _get_or_create_chatbot(
                api_key=resolved_key,
                model=model,
                system_prompt=system_prompt,
                temperature=temperature,
            )
            st.session_state.messages.append({"role": "user", "content": prompt})

            with st.chat_message("assistant"):
                reply = st.write_stream(engine.stream_reply(prompt))

            st.session_state.messages.append({"role": "assistant", "content": reply})
        except Exception as exc:
            if (
                st.session_state.messages
                and st.session_state.messages[-1]["role"] == "user"
                and st.session_state.messages[-1]["content"] == prompt
            ):
                st.session_state.messages.pop()
            st.session_state.chatbot_engine = None
            st.session_state.chatbot_config = None
            st.error(f"呼叫 Gemini API 時發生錯誤：{exc}")


if __name__ == "__main__":
    main()
