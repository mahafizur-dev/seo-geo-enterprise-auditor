import re
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from crawler.http_client import safe_http_get
from crawler.html_parser import analyze_headings, extract_schema_data, count_robots_directives

async def analyze_url_data(url: str) -> dict:
    response, error = await safe_http_get(url)
    if response is None: return {"error": error}
    if not 200 <= response.status_code < 400:
        return {"error": f"HTTP {response.status_code}: page did not return a successful response.", "status_code": response.status_code, "final_url": response.url}
    soup=BeautifulSoup(response.text,"html.parser"); final_url=response.url
    title_tag=soup.find("title"); title=title_tag.get_text(" ",strip=True) if title_tag else "Missing"
    desc=soup.find("meta",attrs={"name":re.compile(r"^description$",re.I)})
    meta_desc=(desc.get("content","").strip() if desc else "") or "Missing"
    robots_tags=soup.find_all("meta",attrs={"name":re.compile(r"^(robots|googlebot)$",re.I)})
    robots_meta=", ".join(x.get("content","").strip() for x in robots_tags if x.get("content")) or "Index, Follow (Default)"
    robots_flags=count_robots_directives(robots_meta)
    canonical_tag=soup.find("link",attrs={"rel":lambda v:v and "canonical" in v})
    canonical=urljoin(final_url,canonical_tag.get("href","").strip()) if canonical_tag and canonical_tag.get("href") else "Missing"
    h1=[x.get_text(" ",strip=True) for x in soup.find_all("h1") if x.get_text(" ",strip=True)]
    headings,questions,hierarchy=analyze_headings(soup)
    host=(urlparse(final_url).hostname or "").lower(); internal=external=nofollow=sponsored=ugc=0
    for a in soup.find_all("a",href=True):
        href=a["href"].strip()
        if href.startswith(("#","mailto:","tel:","javascript:","data:")):continue
        resolved=urlparse(urljoin(final_url,href))
        if resolved.scheme not in ("http","https") or not resolved.hostname:continue
        if resolved.hostname.lower()==host:internal+=1
        else:external+=1
        rel=a.get("rel") or []; rel=rel.split() if isinstance(rel,str) else rel; rel={str(x).lower() for x in rel}
        nofollow += "nofollow" in rel; sponsored += "sponsored" in rel; ugc += "ugc" in rel
    imgs=soup.find_all("img"); missing=sum(not x.has_attr("alt") for x in imgs); empty=sum(x.has_attr("alt") and not str(x.get("alt","")).strip() for x in imgs)
    # Keep schema extraction from the unmodified document.
    schema_types,entities,invalid=extract_schema_data(soup)
    og=soup.find("meta",attrs={"property":"og:site_name"})
    if og and og.get("content"): entities=sorted(set(entities+[og["content"].strip()]))[:30]
    for noisy in soup(["script","style","noscript","svg","nav","footer","header","aside","form"]):noisy.decompose()
    main=soup.find("main") or soup.find("article") or soup.body or soup
    clean=main.get_text(separator=" ",strip=True); words=len(clean.split())
    stats=len(re.findall(r"\b\d+(?:[.,]\d+)?\s?%|৳\s?\d[\d,]*(?:\.\d+)?|\$\s?\d[\d,]*(?:\.\d+)?",clean))
    return {"final_url":final_url,"status_code":response.status_code,"title":title,"title_length":len(title) if title!="Missing" else 0,"meta_description":meta_desc,"meta_description_length":len(meta_desc) if meta_desc!="Missing" else 0,"robots_meta":robots_meta,"robots_noindex":robots_flags["noindex"],"robots_nofollow":robots_flags["nofollow"],"canonical":canonical,"h1_count":len(h1),"headings":headings,"heading_hierarchy_issues":hierarchy,"question_headings":questions,"question_headings_count":len(questions),"word_count":words,"internal_links":internal,"external_links":external,"nofollow_links":nofollow,"sponsored_links":sponsored,"ugc_links":ugc,"total_images":len(imgs),"missing_alt":missing,"empty_alt":empty,"schema_types":schema_types,"invalid_jsonld_blocks":invalid,"structured_entity_signals":entities,"lists_count":len(main.find_all(["ul","ol"])),"tables_count":len(main.find_all("table")),"blockquotes_count":len(main.find_all("blockquote")),"stats_mentions":stats,"x_robots_tag":response.headers.get("x-robots-tag","Not set"),"content_type":response.headers.get("content-type","")}
