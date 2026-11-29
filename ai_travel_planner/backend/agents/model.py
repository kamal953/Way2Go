import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq


load_dotenv()


class ModelConfigurationError(RuntimeError):
    """Raised when Groq configuration is missing or invalid."""


def get_groq_model() -> ChatGroq:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ModelConfigurationError(
            "GROQ_API_KEY is missing. Copy .env.example to .env and add a Groq API key."
        )

    try:
        return ChatGroq(
            api_key=api_key,
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
            temperature=float(os.getenv("GROQ_TEMPERATURE", "0.2")),
            max_tokens=int(os.getenv("GROQ_MAX_TOKENS", "2248")),
            timeout=30,
            max_retries=1,
        )
    except (TypeError, ValueError) as exc:
        raise ModelConfigurationError(
            "Groq model settings are invalid. Check GROQ_TEMPERATURE and GROQ_MAX_TOKENS."
        ) from exc


def describe_groq_error(exc: Exception) -> str:
    message = str(exc).lower()
    if "401" in message or "authentication" in message or "api key" in message:
        return "Groq authentication failed. Check GROQ_API_KEY."
    if "429" in message or "rate limit" in message or "quota" in message:
        return "Groq rate limit or free quota exhausted. Try again later."
    if "timeout" in message or "timed out" in message:
        return "Groq request timed out. Try again with a shorter request."
    return f"Groq request failed: {exc}"
