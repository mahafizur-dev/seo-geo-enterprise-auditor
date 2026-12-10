import json,re
from typing import Any
from bs4 import BeautifulSoup
QUESTION_START=re.compile(r"^(what|how|why|when|where|which|who|whom|whose|can|could|would|should|is|are|am|do|does|did|will|was|were|has|have|had)\b",re.I)
def extract_schema_data(soup:BeautifulSoup):
    types=set(); entities=set(); invalid=0
    def walk(v:Any):
        if isinstance(v,list):
            for x in v:walk(x)
        elif isinstance(v,dict):
            t=v.get("@type")
            if isinstance(t,str):types.add(t)
            elif isinstance(t,list):types.update(x for x in t if isinstance(x,str))
            for k in ("name","headline","alternateName"):
                x=v.get(k)
                if isinstance(x,str) and x.strip():entities.add(x.strip())
                elif isinstance(x,list):entities.update(y.strip() for y in x if isinstance(y,str) and y.strip())
            for x in v.values():
                if isinstance(x,(dict,list)):walk(x)
    for script in soup.find_all("script",attrs={"type":re.compile(r"application/ld\+json",re.I)}):
        raw=script.get_text(strip=True)
        if raw:
            try:walk(json.loads(raw))
            except json.JSONDecodeError:invalid+=1
    return sorted(types),sorted(entities)[:30],invalid
def analyze_headings(soup:BeautifulSoup):
    tags=soup.find_all([f"h{i}" for i in range(1,7)])
    headings=[f"{t.name.upper()}: {t.get_text(' ',strip=True)}" for t in tags if t.get_text(' ',strip=True)]
    questions=[]; issues=[]; prev=0
    for tag in tags:
        txt=tag.get_text(' ',strip=True)
        if not txt:continue
        level=int(tag.name[1])
        if "?" in txt or QUESTION_START.search(txt):questions.append(txt)
        if prev and level>prev+1:issues.append(f"Heading level skipped: H{prev} to H{level} at '{txt}'.")
        prev=level
    return headings[:50],questions,issues
def count_robots_directives(content:str):
    d=[x.strip().lower() for x in content.split(",")]
    return {"noindex":"noindex" in d or "none" in d,"nofollow":"nofollow" in d or "none" in d,"noarchive":"noarchive" in d}
