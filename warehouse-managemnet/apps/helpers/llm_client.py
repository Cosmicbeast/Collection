"""Factory for creating the configured chat model client."""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel

from apps.helpers.config import Settings, get_settings


def create_chat_model(settings: Settings | None = None) -> BaseChatModel:
    """Instantiate the configured LLM client (Gemini, OpenAI, or Ollama)."""
    cfg = settings or get_settings()

    if cfg.llm_provider == "gemini":
        if not cfg.gemini_api_key or cfg.gemini_api_key == "your-gemini-api-key-here":
            raise ValueError("GEMINI_API_KEY is not configured in .env")
        from langchain_google_genai import ChatGoogleGenerativeAI

        extra_kwargs = {"thinking_level": "minimal"} if cfg.llm_model.startswith("gemini-3") else {}
        return ChatGoogleGenerativeAI(
            model=cfg.llm_model,
            google_api_key=cfg.gemini_api_key,
            timeout=60,
            max_retries=4,
            **extra_kwargs,
        )

    if cfg.llm_provider == "openai":
        if not cfg.openai_api_key or cfg.openai_api_key == "your-openai-api-key-here":
            raise ValueError("OPENAI_API_KEY is not configured in .env")
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=cfg.llm_model,
            api_key=cfg.openai_api_key,
            temperature=0,
        )

    if cfg.llm_provider == "ollama":
        try:
            from langchain_ollama import ChatOllama
        except ImportError as exc:
            raise ImportError(
                "Install langchain-ollama (`uv add langchain-ollama`) to use Ollama."
            ) from exc

        return ChatOllama(
            model=cfg.llm_model,
            base_url=cfg.ollama_base_url,
            temperature=0,
        )

    raise ValueError(f"Unsupported LLM_PROVIDER: {cfg.llm_provider}")
