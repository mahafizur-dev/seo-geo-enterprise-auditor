import asyncio
from dataclasses import dataclass
from urllib.parse import urljoin
import aiohttp
from security.url_validator import validate_url
from security.dns_resolver import SafePublicResolver

USER_AGENT="Mozilla/5.0 (compatible; SEO-GEO-Auditor/3.0; +https://presswayy.com)"
DEFAULT_TIMEOUT=15.0; MAX_REDIRECTS=5; MAX_RESPONSE_BYTES=5*1024*1024
@dataclass
class FetchResult:
    url: str
    status_code: int
    headers: dict[str,str]
    text: str
async def read_limited_body(response: aiohttp.ClientResponse,max_bytes:int=MAX_RESPONSE_BYTES)->bytes:
    body=bytearray()
    async for chunk in response.content.iter_chunked(65536):
        body.extend(chunk)
        if len(body)>max_bytes: raise ValueError(f"Response exceeds the {max_bytes}-byte size limit.")
    return bytes(body)
async def safe_http_get(url:str,max_redirects:int=MAX_REDIRECTS,timeout:float=DEFAULT_TIMEOUT)->tuple[FetchResult|None,str]:
    current=url; tc=aiohttp.ClientTimeout(total=timeout,connect=min(timeout,7.0),sock_read=timeout)
    connector=aiohttp.TCPConnector(resolver=SafePublicResolver(),use_dns_cache=False,limit=10,ssl=True)
    try:
        async with aiohttp.ClientSession(connector=connector,timeout=tc,headers={"User-Agent":USER_AGENT,"Accept":"text/html,application/xhtml+xml,application/xml,text/plain,*/*"},trust_env=False,cookie_jar=aiohttp.DummyCookieJar(),auto_decompress=True) as session:
            for n in range(max_redirects+1):
                ok,msg=validate_url(current)
                if not ok:return None,msg
                async with session.get(current,allow_redirects=False) as resp:
                    if resp.status in {301,302,303,307,308}:
                        loc=resp.headers.get("Location")
                        if not loc:return None,f"Redirect Error: HTTP {resp.status} without a Location header."
                        if n>=max_redirects:return None,f"Redirect Error: Exceeded maximum {max_redirects} redirects."
                        nxt=urljoin(str(resp.url),loc); ok,msg=validate_url(nxt)
                        if not ok:return None,f"Blocked redirect destination: {msg}"
                        current=nxt; continue
                    raw=await read_limited_body(resp)
                    try: body=raw.decode(resp.charset or "utf-8",errors="replace")
                    except LookupError: body=raw.decode("utf-8",errors="replace")
                    return FetchResult(str(resp.url),resp.status,{k.lower():v for k,v in resp.headers.items()},body),"OK"
    except asyncio.TimeoutError:return None,f"Timeout Error: Server took longer than {timeout}s."
    except aiohttp.ClientConnectorCertificateError:return None,"TLS Error: Certificate verification failed."
    except aiohttp.ClientError as exc:return None,f"HTTP Client Error: {exc}"
    except (OSError,ValueError) as exc:return None,f"Request blocked or failed: {exc}"
    except Exception as exc:return None,f"Unexpected fetch error: {exc}"
    return None,"Request failed without a response."
