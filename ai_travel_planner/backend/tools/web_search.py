
import os
from typing import Any

from dotenv import load_dotenv
from tavily import TavilyClient


load_dotenv()


class WebSearchError(RuntimeError):
    """Raised when Tavily search cannot be completed."""


def search_web(
    query: str,
    max_results: int = 5,
    search_depth: str = "basic",
    topic: str = "general",
) -> list[dict[str, Any]]:

    cleaned_query = query.strip()

    if not cleaned_query:
        return []

    api_key = os.getenv("TAVILY_API_KEY")

    if not api_key:
        raise WebSearchError(
            "TAVILY_API_KEY is missing. Add it to your backend .env file."
        )

    if search_depth not in ("basic", "advanced"):
        search_depth = "basic"

    if topic not in ("general", "news", "finance"):
        topic = "general"

    try:
        client = TavilyClient(api_key=api_key)

        response = client.search(
            query=cleaned_query,
            max_results=max(1, min(max_results, 10)),
            search_depth=search_depth,
            topic=topic,
            include_answer=False,
        )

    except Exception as exc:
        message = str(exc).lower()

        if "401" in message or "authentication" in message or "api key" in message:
            raise WebSearchError(
                "Tavily authentication failed. Check TAVILY_API_KEY."
            ) from exc

        if "429" in message or "quota" in message or "limit" in message:
            raise WebSearchError(
                "Tavily free quota or request limit exhausted. Try again later."
            ) from exc

        raise WebSearchError(f"Tavily search failed: {exc}") from exc

    results = response.get("results", []) if isinstance(response, dict) else []

    cleaned_results = []
    seen_urls = set()

    for result in results:
        url = str(result.get("url") or "").strip()

        if not url or url in seen_urls:
            continue

        seen_urls.add(url)

        cleaned_results.append({
            "title": str(result.get("title") or "").strip() or None,
            "url": url,
            "content": str(result.get("content") or "").strip()[:1200] or None,
        })

    return cleaned_results
