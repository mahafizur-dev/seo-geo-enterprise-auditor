def analyze_advanced_seo(data: dict) -> list[str]:
    findings=[]
    if data.get("title")=="Missing": findings.append("Title tag is missing.")
    elif not 30 <= data.get("title_length",0) <= 60: findings.append(f"Review title length ({data.get('title_length')} characters); this is a heuristic, not a Google limit.")
    if data.get("meta_description")=="Missing": findings.append("Meta description is missing.")
    elif not 70 <= data.get("meta_description_length",0) <= 160: findings.append("Review meta description length; display truncation varies by query and device.")
    if data.get("canonical")=="Missing": findings.append("Canonical link is missing.")
    if data.get("robots_noindex") or "noindex" in data.get("x_robots_tag","").lower(): findings.append("A noindex directive was detected; verify indexing intent.")
    if data.get("h1_count") != 1: findings.append(f"Found {data.get('h1_count')} H1 elements; review the page's primary heading structure.")
    if data.get("missing_alt"): findings.append(f"{data['missing_alt']} images have no ALT attribute.")
    if data.get("invalid_jsonld_blocks"): findings.append(f"{data['invalid_jsonld_blocks']} JSON-LD block(s) contain invalid JSON.")
    return findings
