from typing import Optional
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from apps.api.app.core.config import get_settings


def get_chat_model(
    model_name: str | None = None,
    temperature: float = 0.0,
    api_key: Optional[str] = None,
) -> BaseChatModel:
    """Create a configured LangChain ChatModel instance.

    Temperature defaults to 0.0 for deterministic, repeatable code-review reasoning.
    """
    settings = get_settings()
    resolved_key = api_key or settings.active_key
    if not resolved_key:
        raise ValueError(
            f"{settings.AI_PROVIDER.upper()}_API_KEY is not configured."
        )

    return ChatOpenAI(
        model=model_name or ("gemini-3.5-flash-lite" if settings.AI_PROVIDER == "gemini" else settings.REVIEW_MODEL),
        base_url=settings.model_url,
        temperature=temperature,
        api_key=resolved_key,
        timeout=30,
        max_retries=1,
    )


def get_embeddings(*, timeout: int = 30) -> OpenAIEmbeddings:
    settings = get_settings()
    if not settings.active_key:
        raise ValueError(f"{settings.AI_PROVIDER.upper()}_API_KEY is not configured.")
    gemini = settings.AI_PROVIDER == "gemini"
    return OpenAIEmbeddings(
        model="gemini-embedding-2" if gemini else settings.EMBEDDING_MODEL,
        api_key=settings.active_key,
        base_url=settings.model_url,
        check_embedding_ctx_length=not gemini,
        model_kwargs={"encoding_format": "float"} if gemini else {},
        timeout=timeout,
        max_retries=1,
    )
