from typing import Optional
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI
from apps.api.app.core.config import get_settings


def get_chat_model(
    model_name: str = "gpt-4o-mini",
    temperature: float = 0.0,
    api_key: Optional[str] = None,
) -> BaseChatModel:
    """Create a configured LangChain ChatModel instance.

    Temperature defaults to 0.0 for deterministic, repeatable code-review reasoning.
    """
    settings = get_settings()
    resolved_key = api_key or settings.OPENAI_API_KEY
    if not resolved_key:
        raise ValueError(
            "OPENAI_API_KEY is not configured. Set it in .env or pass a BaseChatModel directly."
        )

    return ChatOpenAI(
        model=model_name,
        temperature=temperature,
        api_key=resolved_key,
        timeout=30,
        max_retries=1,
    )
