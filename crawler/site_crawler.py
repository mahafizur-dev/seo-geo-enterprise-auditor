"""Bounded, same-host website crawler for SEO discovery."""
import asyncio
import json
import re
import xml.etree.ElementTree as ET
from collections import deque
from urllib.parse import urldefrag, urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup
from crawler.http_client import safe_http_get
from security.url_validator import validate_url

USER_AGENT = "SEO-GEO-Auditor"
MAX_SITEMAP_FILES = 20


def _normalize_url(url: str) -> str | None:
    url, _ = urldefrag(url)
    try:
        p = urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname:
            return None
        # Remove default ports and normalize host/scheme while retaining path and query.
        host = p.hostname.lower()
        netloc = host
        if p.port and not ((p.scheme == "http" and p.port == 80) or (p.scheme == "https" and p.port == 443)):
            netloc = f"{host}:{p.port}"
        path = p.path or "/"
        normalized = urlunparse((p.scheme.lower(), netloc, path, "", p.query, ""))
        ok, _ = validate_url(normalized)
        return normalized if ok else None
    except (ValueError, TypeError):
        return None


def _same_host(url: str, hostname: str) -> bool:
    try:
        return urlparse(url).hostname.lower() == hostname.lower()
    except (AttributeError, TypeError):
        return False


async def _load_robots(start_url: str):
    p = urlparse(start_url)
    robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
    result, _ = await safe_http_get(robots_url)
    parser = RobotFileParser()
    parser.set_url(robots_url)
    if result and result.status_code < 400:
        parser.parse(result.text.splitlines())
    else:
        parser.parse([])
    return parser


async def _sitemap_urls(start_url: str, hostname: str) -> list[str]:
    p = urlparse(start_url)
    robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
    sitemap_candidates = [f"{p.scheme}://{p.netloc}/sitemap.xml"]
    robots, _ = await safe_http_get(robots_url)
    if robots and robots.status_code < 400:
        for line in robots.text.splitlines():
            if line.lower().startswith("sitemap:"):
                candidate = _normalize_url(line.split(":", 1)[1].strip())
                if candidate and _same_host(candidate, hostname):
                    sitemap_candidates.append(candidate)

    found, seen_files = set(), set()
    while sitemap_candidates and len(seen_files) < MAX_SITEMAP_FILES:
        sitemap = sitemap_candidates.pop(0)
        if sitemap in seen_files:
            continue
        seen_files.add(sitemap)
        response, _ = await safe_http_get(sitemap)
        if not response or response.status_code >= 400:
            continue
        try:
            root = ET.fromstring(response.text)
        except ET.ParseError:
            continue
        root_type = root.tag.split("}")[-1].lower()
        for node in root.iter():
            if node.tag.split("}")[-1].lower() != "loc" or not node.text:
                continue
            loc = _normalize_url(node.text.strip())
            if not loc or not _same_host(loc, hostname):
                continue
            if root_type == "sitemapindex":
                if loc not in seen_files and len(seen_files) + len(sitemap_candidates) < MAX_SITEMAP_FILES:
                    sitemap_candidates.append(loc)
            elif root_type == "urlset":
                found.add(loc)
    return sorted(found)


async def crawl_website(domain_url: str, max_pages: int = 500, max_depth: int = 10) -> str:
    """Discover same-host URLs using internal links and XML sitemaps."""
    start = _normalize_url(domain_url)
    if not start:
        return json.dumps({"error": "Invalid website URL. Provide a public HTTP or HTTPS URL."}, ensure_ascii=False)
    if not isinstance(max_pages, int) or not 1 <= max_pages <= 5000:
        return json.dumps({"error": "max_pages must be an integer between 1 and 5000."}, ensure_ascii=False)
    if not isinstance(max_depth, int) or not 0 <= max_depth <= 20:
        return json.dumps({"error": "max_depth must be an integer between 0 and 20."}, ensure_ascii=False)

    hostname = urlparse(start).hostname
    robots = await _load_robots(start)
    sitemap = await _sitemap_urls(start, hostname)
    queue = deque([(start, 0)])
    queued = {start}
    # Sitemap URLs are discovered URLs; add them as crawl candidates, bounded by max_pages.
    for item in sitemap:
        if item not in queued:
            queued.add(item)
            queue.append((item, 0))

    crawled, errors = [], []
    semaphore = asyncio.Semaphore(5)

    async def fetch_one(url):
        async with semaphore:
            if not robots.can_fetch(USER_AGENT, url):
                return url, None, "Blocked by robots.txt"
            response, error = await safe_http_get(url)
            return url, response, error

    while queue and len(crawled) < max_pages:
        batch = []
        while queue and len(batch) < min(5, max_pages - len(crawled)):
            url, depth = queue.popleft()
            batch.append((url, depth))
        results = await asyncio.gather(*(fetch_one(url) for url, _ in batch))
        for (requested_url, depth), (_, response, error) in zip(batch, results):
            if response is None:
                errors.append({"url": requested_url, "error": error})
                continue
            final_url = _normalize_url(response.url) or requested_url
            if not _same_host(final_url, hostname):
                errors.append({"url": requested_url, "error": "Redirected outside the starting hostname; not crawled."})
                continue
            record = {
                "url": final_url,
                "status_code": response.status_code,
                "content_type": response.headers.get("content-type", ""),
                "depth": depth,
            }
            crawled.append(record)
            if depth >= max_depth or "html" not in record["content_type"].lower():
                continue
            soup = BeautifulSoup(response.text, "html.parser")
            for anchor in soup.find_all("a", href=True):
                target = _normalize_url(urljoin(final_url, anchor["href"].strip()))
                if target and _same_host(target, hostname) and target not in queued:
                    queued.add(target)
                    queue.append((target, depth + 1))

    return json.dumps({
        "website": f"{urlparse(start).scheme}://{urlparse(start).netloc}",
        "crawl_summary": {
            "urls_crawled": len(crawled),
            "sitemap_urls_discovered": len(sitemap),
            "failed_or_blocked": len(errors),
            "max_pages": max_pages,
            "max_depth": max_depth,
            "remaining_discovered_urls": len(queue),
            "limit_reached": bool(queue) and len(crawled) >= max_pages,
        },
        "pages": crawled,
        "errors": errors[:200],
        "note": "Crawls same-host URLs discoverable from internal links and XML sitemaps. Respects robots.txt. JavaScript-rendered links are not discovered. Limits may stop the crawl before every URL is reached."
    }, ensure_ascii=False, indent=2)
