"""Additional SEO/GEO MCP tool implementations.

External integrations fail closed: no metrics are synthesized when credentials or APIs
are unavailable. All crawls reuse the project's SSRF-aware HTTP client.
"""
from __future__ import annotations
import asyncio, json, os, re
from collections import Counter, defaultdict
from datetime import date
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from crawler.http_client import safe_http_get
from crawler.site_crawler import crawl_website
from analyzers.technical_seo import analyze_url_data
from analyzers.crawler_analyzer import analyze_crawler_references

STOPWORDS = set("a an the and or but if then of to in on at for from by with is are was were be been being this that these those it its as we our you your they their i he she them his her not no can could should would will may might how what why when where which who about into over under more most less very also than so do does did have has had".split())


def _json(obj): return json.dumps(obj, ensure_ascii=False, indent=2)
def _tokens(text): return [x.lower() for x in re.findall(r"[\w'-]{2,}", text, re.UNICODE) if x.lower() not in STOPWORDS]
def _page_text(soup):
    clone = BeautifulSoup(str(soup), "html.parser")
    for x in clone(["script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "form"]): x.decompose()
    main = clone.find("main") or clone.find("article") or clone.body or clone
    return main.get_text(" ", strip=True), main

async def google_search_console(site_url:str, start_date:str, end_date:str, dimensions:str="query,page", row_limit:int=100)->str:
    """Query GSC Search Analytics using a Google service-account JSON file."""
    if not (re.fullmatch(r"\d{4}-\d{2}-\d{2}", start_date or "") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", end_date or "")):
        return _json({"error":"Dates must use YYYY-MM-DD."})
    try:
        date.fromisoformat(start_date); date.fromisoformat(end_date)
        if start_date > end_date: raise ValueError()
    except ValueError: return _json({"error":"Invalid date range."})
    if not 1 <= int(row_limit) <= 25000: return _json({"error":"row_limit must be 1–25000."})
    credential_path=os.getenv("GOOGLE_APPLICATION_CREDENTIALS") or os.getenv("GSC_SERVICE_ACCOUNT_FILE")
    if not credential_path:
        return _json({"error":"Google Search Console credentials are not configured.","setup":["Create/use a Google Cloud service account with Search Console API enabled.","Add its service-account email as a user for the verified GSC property.","Set GSC_SERVICE_ACCOUNT_FILE or GOOGLE_APPLICATION_CREDENTIALS to the JSON key path."],"metrics_returned":False})
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import Request
        creds=service_account.Credentials.from_service_account_file(credential_path,scopes=["https://www.googleapis.com/auth/webmasters.readonly"])
        creds.refresh(Request())
        import aiohttp
        dims=[x.strip() for x in (dimensions or "").split(",") if x.strip()]
        allowed={"query","page","country","device","searchAppearance","date"}
        if any(x not in allowed for x in dims): return _json({"error":f"dimensions must be from {sorted(allowed)}"})
        endpoint="https://www.googleapis.com/webmasters/v3/sites/"+__import__('urllib.parse').parse.quote(site_url,safe="")+"/searchAnalytics/query"
        payload={"startDate":start_date,"endDate":end_date,"dimensions":dims,"rowLimit":int(row_limit),"dataState":"final"}
        timeout=aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(endpoint,json=payload,headers={"Authorization":f"Bearer {creds.token}"}) as resp:
                body=await resp.text()
                if resp.status>=400:return _json({"error":"Search Console API request failed.","status":resp.status,"details":body[:2000],"metrics_returned":False})
                data=json.loads(body)
        rows=data.get("rows",[])
        totals={"clicks":sum(x.get("clicks",0) for x in rows),"impressions":sum(x.get("impressions",0) for x in rows)}
        totals["ctr"]=round(totals["clicks"]/totals["impressions"],6) if totals["impressions"] else 0
        totals["weighted_average_position"]=round(sum(x.get("position",0)*x.get("impressions",0) for x in rows)/totals["impressions"],2) if totals["impressions"] else None
        return _json({"site_url":site_url,"date_range":{"start":start_date,"end":end_date},"dimensions":dims,"rows":rows,"returned_rows":len(rows),"returned_row_aggregates_not_property_totals":totals,"note":"Aggregates are computed only over returned rows; average position is impression-weighted."})
    except ImportError:return _json({"error":"Install google-auth and requests to enable GSC integration.","metrics_returned":False})
    except Exception as e:return _json({"error":f"GSC integration failed: {type(e).__name__}: {e}","metrics_returned":False})

async def pagespeed_insights(url:str, strategy:str="mobile", api_key:str="")->str:
    if strategy not in ("mobile","desktop"): return _json({"error":"strategy must be mobile or desktop."})
    key=api_key or os.getenv("PAGESPEED_INSIGHTS_API_KEY","")
    try:
        import aiohttp
        params={"url":url,"strategy":strategy,"category":["performance","accessibility","best-practices","seo"]}
        if key:params["key"]=key
        timeout=aiohttp.ClientTimeout(total=90)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get("https://www.googleapis.com/pagespeedonline/v5/runPagespeed",params=params) as resp:
                body=await resp.text()
                if resp.status>=400:return _json({"error":"PageSpeed Insights API request failed.","status":resp.status,"details":body[:2000]})
                raw=json.loads(body)
        lh=raw.get("lighthouseResult",{}); cats=lh.get("categories",{}); audits=lh.get("audits",{})
        metrics={}
        for keyname in ("first-contentful-paint","largest-contentful-paint","total-blocking-time","cumulative-layout-shift","speed-index","interaction-to-next-paint"):
            a=audits.get(keyname)
            if a:metrics[keyname]={"display_value":a.get("displayValue"),"numeric_value":a.get("numericValue"),"score":a.get("score"),"description":a.get("description")}
        return _json({"requested_url":url,"final_url":lh.get("finalDisplayedUrl"),"strategy":strategy,"performance_score":cats.get("performance",{}).get("score"),"category_scores":{k:v.get("score") for k,v in cats.items()},"lab_metrics":metrics,"core_web_vitals_field_data":raw.get("loadingExperience",{}).get("metrics"),"origin_field_data":raw.get("originLoadingExperience",{}).get("metrics"),"fetch_time":lh.get("fetchTime"),"environment":lh.get("environment"),"note":"Lighthouse lab metrics and CrUX field metrics are different datasets. Missing field data means unavailable, not zero."})
    except Exception as e:return _json({"error":f"PageSpeed Insights failed: {type(e).__name__}: {e}"})

async def schema_validation(url:str)->str:
    response,error=await safe_http_get(url)
    if response is None:return _json({"error":error})
    soup=BeautifulSoup(response.text,"html.parser"); blocks=[]; errors=[]; warnings=[]
    for idx,tag in enumerate(soup.find_all("script",attrs={"type":re.compile(r"application/ld\+json",re.I)}),1):
        raw=tag.string or tag.get_text()
        try: obj=json.loads(raw)
        except Exception as e:
            errors.append({"block":idx,"type":"invalid_json","message":str(e)});continue
        nodes=[]
        def walk(v):
            if isinstance(v,list):
                for z in v:walk(z)
            elif isinstance(v,dict):
                if "@type" in v:nodes.append(v)
                for z in v.values():
                    if isinstance(z,(dict,list)):walk(z)
        walk(obj)
        if not nodes:warnings.append({"block":idx,"type":"no_typed_entity","message":"JSON parses but no @type entity was found."})
        for n in nodes:
            typ=n.get("@type"); typ=typ if isinstance(typ,str) else ",".join(typ) if isinstance(typ,list) else str(typ)
            required={"Article":["headline","author","datePublished"],"Product":["name"],"Organization":["name"],"LocalBusiness":["name","address"],"BreadcrumbList":["itemListElement"],"FAQPage":["mainEntity"]}
            short=typ.rsplit("/",1)[-1].rsplit(":",1)[-1]
            missing=[p for p in required.get(short,[]) if not n.get(p)]
            if missing:warnings.append({"block":idx,"type":"commonly_expected_properties_missing","schema_type":typ,"properties":missing,"message":"Advisory checks only; requirements vary by schema type and Google feature."})
        blocks.append({"block":idx,"schema_types":sorted({str(n.get('@type')) for n in nodes}),"entities_found":len(nodes),"json_valid":True})
    return _json({"url":response.url,"http_status":response.status_code,"jsonld_blocks":len(blocks)+len([e for e in errors if e['type']=='invalid_json']),"valid_blocks":blocks,"errors":errors,"warnings":warnings,"scope":"JSON-LD syntax and limited heuristic property checks. Not equivalent to Schema.org Validator or Google's Rich Results Test; does not validate every vocabulary or eligibility rule."})

async def broken_link_checker(domain_url:str,max_pages:int=500)->str:
    raw=await crawl_website(domain_url,max_pages=max_pages,max_depth=10)
    try:data=json.loads(raw)
    except Exception:return raw
    if "error" in data:return raw
    pages=data.get("pages",[]); links=[]; seen=set()
    # The site crawler's discovered pages give the candidate URL set. Fetch each unique page
    # and inspect anchors; per-URL safe fetch retains SSRF and redirect protections.
    sem=asyncio.Semaphore(8)
    async def inspect(p):
        async with sem:
            r,e=await safe_http_get(p["url"])
            if not r:return {"source":p["url"],"error":e}
            soup=BeautifulSoup(r.text,"html.parser")
            for a in soup.find_all("a",href=True):
                href=a["href"].strip()
                if href.startswith(("mailto:","tel:","javascript:","#")):continue
                target=urljoin(r.url,href)
                q=urlparse(target)
                if q.scheme not in ("http","https"):continue
                if target not in seen:seen.add(target);links.append((p["url"],target))
            return None
    await asyncio.gather(*(inspect(p) for p in pages if "html" in p.get("content_type","").lower()))
    async def check(item):
        src,target=item
        async with sem:
            r,e=await safe_http_get(target,timeout=12)
            if not r:return {"source_url":src,"target_url":target,"status":None,"error":e}
            if r.status_code>=400:return {"source_url":src,"target_url":target,"status":r.status_code,"error":"HTTP error"}
            return None
    results=await asyncio.gather(*(check(x) for x in links))
    broken=[x for x in results if x]
    return _json({"website":data.get("website"),"pages_inspected":len(pages),"unique_links_checked":len(links),"broken_links":broken,"broken_count":len(broken),"crawler_summary":data.get("crawl_summary"),"note":"Checks HTTP response failures; some sites block automated HEAD/GET requests or require authentication. Fragment-only links are ignored; redirects are treated as successful when final response is successful."})

async def keyword_analysis(url:str,target_keywords:str="")->str:
    d=await analyze_url_data(url)
    if "error" in d:return _json(d)
    r,_=await safe_http_get(url)
    soup=BeautifulSoup(r.text,"html.parser"); text,main=_page_text(soup)
    title=(soup.title.get_text(" ",strip=True) if soup.title else "")
    h1=" ".join(x.get_text(" ",strip=True) for x in soup.find_all("h1")); headings=" ".join(x.get_text(" ",strip=True) for x in soup.find_all(["h2","h3","h4"]))
    terms=[x.strip() for x in re.split(r"[,\n]",target_keywords or "") if x.strip()]
    if not terms:terms=[w for w,_ in Counter(_tokens(text)).most_common(20)]
    body_tokens=_tokens(text); total=max(1,len(body_tokens)); out=[]
    for term in terms[:100]:
        t=term.lower(); count=len(re.findall(r"(?<!\w)"+re.escape(t)+r"(?!\w)",text.lower())); out.append({"keyword":term,"body_occurrences":count,"body_density_percent":round(count/total*100,2),"in_title":t in title.lower(),"in_h1":t in h1.lower(),"in_subheading":t in headings.lower(),"coverage":"strong" if count>=3 and t in headings.lower() else "partial" if count else "not_found"})
    return _json({"url":d["final_url"],"word_count":d["word_count"],"terms_analyzed":len(out),"keyword_coverage":out,"method":"Exact phrase occurrence and placement checks; this is not semantic relevance or a recommended keyword-density target."})

async def content_gap_analysis(my_url:str,competitor_url:str)->str:
    async def extract(u):
        r,e=await safe_http_get(u)
        if not r:return None,e
        s=BeautifulSoup(r.text,"html.parser"); txt,main=_page_text(s)
        heads=[x.get_text(" ",strip=True) for x in main.find_all(["h1","h2","h3"]) if x.get_text(" ",strip=True)]
        words=Counter(_tokens(txt)); phrases=Counter(" ".join(_tokens(h)) for h in heads if len(_tokens(h))>=2)
        return {"url":r.url,"headings":heads,"terms":words,"heading_phrases":phrases,"word_count":len(_tokens(txt))},None
    (mine,me),(comp,ce)=await asyncio.gather(extract(my_url),extract(competitor_url))
    if not mine:return _json({"error":f"Your URL failed: {me}"})
    if not comp:return _json({"error":f"Competitor URL failed: {ce}"})
    myterms=set(mine["terms"]); cterms=set(comp["terms"])
    gap=[{"term":t,"competitor_count":comp["terms"][t]} for t in sorted(cterms-myterms,key=lambda x:(-comp["terms"][x],x))[:100] if len(t)>2]
    return _json({"your_url":mine["url"],"competitor_url":comp["url"],"your_word_count":mine["word_count"],"competitor_word_count":comp["word_count"],"competitor_terms_not_detected_on_your_page":gap,"your_headings":mine["headings"],"competitor_headings":comp["headings"],"competitor_heading_topics_not_in_yours":sorted(set(comp["headings"])-set(mine["headings"])),"method":"Lexical and heading comparison only. Topic gaps are candidates for human review, not proof of search demand or ranking opportunity."})

async def internal_linking_analysis(domain_url:str,max_pages:int=500)->str:
    raw=await crawl_website(domain_url,max_pages=max_pages,max_depth=10)
    try:data=json.loads(raw)
    except Exception:return raw
    if "error" in data:return raw
    urls=[p["url"] for p in data.get("pages",[]) if "html" in p.get("content_type","").lower() and 200<=p.get("status_code",0)<400]
    host=urlparse(data.get("website",domain_url)).hostname; graph=defaultdict(set); titles={}; counts=Counter(); orphan=[]
    sem=asyncio.Semaphore(8)
    async def get(u):
        async with sem:
            r,e=await safe_http_get(u)
            if not r:return u,None
            s=BeautifulSoup(r.text,"html.parser"); titles[u]=s.title.get_text(" ",strip=True) if s.title else ""
            for a in s.find_all("a",href=True):
                target=urljoin(r.url,a["href"].strip()); p=urlparse(target)
                if p.hostname==host and target in urls:graph[u].add(target);counts[target]+=1
            return u,True
    await asyncio.gather(*(get(u) for u in urls))
    for u in urls:
        if counts[u]==0 and u.rstrip("/")!=data.get("website","").rstrip("/"):orphan.append(u)
    suggestions=[]
    for src in urls:
        for dst in urls:
            if src==dst or dst in graph[src]:continue
            common=set(_tokens(titles.get(src,""))) & set(_tokens(titles.get(dst,"")))
            if len(common)>=2:suggestions.append({"source_url":src,"candidate_target_url":dst,"shared_title_terms":sorted(common)[:8],"reason":"Related title vocabulary; manually verify contextual relevance before linking."})
    return _json({"website":data.get("website"),"pages_analyzed":len(urls),"internal_inlink_counts":dict(counts),"pages_with_no_internal_inlinks_in_crawl":orphan,"link_opportunities":suggestions[:100],"note":"Only links between discovered crawl pages are counted. Candidate links are lexical suggestions, not automatic recommendations."})

async def geo_content_audit(url:str)->str:
    d=await analyze_url_data(url)
    if "error" in d:return _json(d)
    r,_=await safe_http_get(url); soup=BeautifulSoup(r.text,"html.parser"); text,main=_page_text(soup)
    questions=[]; answers=[]
    for h in main.find_all(["h2","h3","h4"]):
        q=h.get_text(" ",strip=True)
        if "?" in q or re.match(r"^(what|how|why|when|where|which|who|can|does|is|are|do)\b",q,re.I):
            nxt=h.find_next_sibling(); snippet=nxt.get_text(" ",strip=True)[:500] if nxt else ""
            questions.append({"question_heading":q,"following_answer_excerpt":snippet,"answer_present":bool(snippet)})
    main_text=text.lower()
    checks={"has_clear_title":bool(d["title"]!="Missing"),"has_single_h1":d["h1_count"]==1,"has_question_headings":bool(d["question_headings"]),"has_lists":d["lists_count"]>0,"has_tables":d["tables_count"]>0,"has_author_or_organization_signal":bool(re.search(r"author|about us|our team|সম্পর্কে|লেখক",main_text)),"has_citations_or_sources_links":bool(main.find_all("a",href=True)),"has_date_or_updated_signal":bool(re.search(r"updated|published|last modified|প্রকাশ|আপডেট",main_text))}
    return _json({"url":d["final_url"],"word_count":d["word_count"],"checks":checks,"question_answer_coverage":questions,"schema_types":d["schema_types"],"recommendations":[f"Review: {k.replace('_',' ')}" for k,v in checks.items() if not v],"limitations":"Observable structure only. Does not assess factual accuracy, source authority, model retrieval, or actual AI citations."})

async def ai_crawler_analysis(domain_url:str)->str:
    r,e=await safe_http_get(urljoin(domain_url.rstrip('/')+'/', 'robots.txt'))
    if not r:return _json({"error":e})
    lines=analyze_crawler_references(r.text)
    bots=["GPTBot","OAI-SearchBot","ChatGPT-User","ClaudeBot","Claude-SearchBot","PerplexityBot","Google-Extended","Bytespider"]
    return _json({"robots_url":urljoin(domain_url.rstrip('/')+'/', 'robots.txt'),"http_status":r.status_code,"ai_crawler_directives":lines,"known_crawlers":{b:[x for x in lines if b.lower() in x.lower()] for b in bots},"note":"Reports matching robots.txt lines only. It does not prove crawler identity, actual access, or whether a crawler honors the rules."})

async def technical_seo_report(domain_url:str,max_pages:int=500)->str:
    raw=await crawl_website(domain_url,max_pages=max_pages,max_depth=10)
    try:data=json.loads(raw)
    except Exception:return raw
    if "error" in data:return raw
    pages=data.get("pages",[]); findings=[]
    sem=asyncio.Semaphore(8)
    async def audit(p):
        if "html" not in p.get("content_type","").lower() or p.get("status_code",0)>=400:return None
        async with sem:
            d=await analyze_url_data(p["url"])
            if "error" in d:return {"url":p["url"],"error":d["error"]}
            issues=[]
            if d["title"]=="Missing":issues.append("missing_title")
            if d["meta_description"]=="Missing":issues.append("missing_meta_description")
            if d["h1_count"]!=1:issues.append("h1_count_not_one")
            if d["robots_noindex"]:issues.append("noindex_directive")
            if d["missing_alt"]:issues.append(f"{d['missing_alt']}_images_missing_alt")
            if d["invalid_jsonld_blocks"]:issues.append("invalid_jsonld")
            if d["canonical"]=="Missing":issues.append("missing_canonical")
            return {"url":d["final_url"],"http_status":d["status_code"],"title":d["title"],"issues":issues,"metrics":{"word_count":d["word_count"],"h1_count":d["h1_count"],"internal_links":d["internal_links"],"schema_types":d["schema_types"]}}
    reports=await asyncio.gather(*(audit(p) for p in pages)); reports=[x for x in reports if x]
    tally=Counter(i for p in reports for i in p.get("issues",[]))
    # Enrich the consolidated report with GEO and structured-data checks for each
    # successfully audited HTML page, plus crawl-wide link diagnostics.
    html_urls=[p["url"] for p in pages if "html" in p.get("content_type","").lower() and 200<=p.get("status_code",0)<400]
    async def enrich(u):
        geo, schema = await asyncio.gather(geo_content_audit(u), schema_validation(u))
        try:return {"url":u,"geo_content":json.loads(geo),"structured_data":json.loads(schema)}
        except Exception:return {"url":u,"geo_content_raw":geo,"structured_data_raw":schema}
    enriched=await asyncio.gather(*(enrich(u) for u in html_urls))
    links, internal = await asyncio.gather(broken_link_checker(domain_url,max_pages), internal_linking_analysis(domain_url,max_pages))
    try: links_data=json.loads(links)
    except Exception: links_data={"raw_result":links}
    try: internal_data=json.loads(internal)
    except Exception: internal_data={"raw_result":internal}
    psi=await pagespeed_insights(domain_url,"mobile")
    try:psi_data=json.loads(psi)
    except Exception:psi_data={"raw_result":psi}
    return _json({"website":data.get("website"),"crawl_summary":data.get("crawl_summary"),"pages_audited":len(reports),"issue_frequency":dict(tally),"page_findings":reports,"geo_and_schema_findings":enriched,"broken_link_analysis":links_data,"internal_linking_analysis":internal_data,"homepage_pagespeed_insights":psi_data,"google_search_console":"Run google_search_console_performance separately with a date range; credentials and property access are required.","competitor_content_gap":"Run analyze_content_gaps with a competitor URL; no competitor is inferred.","note":"Consolidates implemented local checks, link diagnostics, GEO/schema signals and homepage PageSpeed data. PSI can fail independently. Schema checks are partial heuristics. A crawl limit, robots restrictions, anti-bot controls, or unavailable pages can make coverage incomplete."})
