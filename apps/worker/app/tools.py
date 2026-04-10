from datetime import datetime, timezone

from tavily import TavilyClient

from .config import settings


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def search_web(query: str, max_results: int = 5) -> list[dict]:
    if not settings.tavily_api_key:
        return []
    client = TavilyClient(api_key=settings.tavily_api_key)
    result = client.search(query=query, max_results=max_results)
    return result.get("results", [])
