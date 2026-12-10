import xml.etree.ElementTree as ET
from urllib.parse import urlparse
from crawler.http_client import safe_http_get
from security.url_validator import validate_url
from analyzers.crawler_analyzer import analyze_crawler_references
from analyzers.sitemap_analyzer import analyze_sitemap
AI_CRAWLERS=("GPTBot","OAI-SearchBot","ChatGPT-User","ClaudeBot","Claude-SearchBot","PerplexityBot","Google-Extended","Bytespider")
async def check_ai_crawler_policy(domain_url:str)->str:
    candidate=domain_url if domain_url.startswith(("http://","https://")) else f"https://{domain_url}"
    ok,msg=validate_url(candidate)
    if not ok:return f"DOMAIN URL ERROR: {msg}"
    parsed=urlparse(candidate); base=f"{parsed.scheme}://{parsed.netloc}"; output=[f"=== AI CRAWLER & GEO FILE AUDIT: {base} ==="]
    for path in ("/robots.txt","/llms.txt","/sitemap.xml"):
        result,error=await safe_http_get(base+path,timeout=10.0); output.append(f"\n--- {path} ---")
        if result is None:output.append(f"Fetch failed: {error}"); continue
        output.append(f"HTTP Status: {result.status_code}")
        if result.status_code!=200:output.append("File is not available with HTTP 200."); continue
        content_type=result.headers.get("content-type","").lower(); body=result.text.strip()
        if not body:output.append("File is empty."); continue
        if path=="/sitemap.xml":
            try:
                info=analyze_sitemap(body); output.append(f"Valid XML syntax. Root element: {info['root']}")
                if "url_count" in info:output.append(f"URL entries: {info['url_count']}")
                if "sitemap_count" in info:output.append(f"Sitemap index entries: {info['sitemap_count']}")
                if info.get("warning"):output.append(info["warning"])
            except ET.ParseError as exc:output.append(f"Invalid XML: {exc}")
        elif "text/html" in content_type or body.lower().startswith(("<!doctype html","<html")):
            output.append(f"Invalid {path[1:]} response: HTML was returned.")
        elif path=="/robots.txt":
            output.append("Fetched content (first 4000 characters):"); output.append(body[:4000]); refs=analyze_crawler_references(body)
            output.append("AI crawler references: "+(" | ".join(refs) if refs else "No named AI crawler references found."))
        else:output.append("Fetched content (first 4000 characters):"); output.append(body[:4000])
    output.append("\nInterpretation note: Fetching a file does not establish that a crawler will use it. robots.txt directives must be interpreted within their user-agent groups; this report displays content rather than claiming universal crawler permission.")
    return "\n".join(output)
