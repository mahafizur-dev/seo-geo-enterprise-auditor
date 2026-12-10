from .http_client import safe_http_get, FetchResult
async def fetch_page(url: str):
    return await safe_http_get(url)
