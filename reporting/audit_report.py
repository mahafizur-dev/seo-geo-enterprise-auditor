from analyzers.geo_analyzer import analyze_geo_signals
from analyzers.entity_analyzer import analyze_entities
from analyzers.schema_analyzer import analyze_schema
from analyzers.content_analyzer import analyze_content
from reporting.recommendations import build_recommendations

def format_audit_report(d:dict)->str:
    headings="\n".join(f"- {x}" for x in d["headings"]) if d["headings"] else "No HTML headings detected."
    questions="\n".join(f"- {x}" for x in d["question_headings"]) if d["question_headings"] else "No question-style headings detected."
    hierarchy="\n".join(d["heading_hierarchy_issues"]) if d["heading_hierarchy_issues"] else "No skipped heading levels detected by this check."
    schema=analyze_schema(d); entities=analyze_entities(d); geo=analyze_geo_signals(d); content=analyze_content(d)
    return ("=== SEO + GEO TECHNICAL AUDIT REPORT ===\n"
      f"Target URL: {d['final_url']}\nHTTP Status: {d['status_code']}\n\n"
      "[1. TECHNICAL SEO & METADATA]\n"
      f"- Title ({d['title_length']} chars): {d['title']}\n- Meta Description ({d['meta_description_length']} chars): {d['meta_description']}\n"
      f"- Canonical URL: {d['canonical']}\n- Robots Meta: {d['robots_meta']}\n- X-Robots-Tag: {d.get('x_robots_tag','Not set')}\n"
      f"- Noindex detected: {d['robots_noindex']}\n- Nofollow detected: {d['robots_nofollow']}\n- H1 Count: {d['h1_count']}\n"
      f"- Editorial Word Count: {content['editorial_word_count']}\n- Images: {d['total_images']} total | {d['missing_alt']} missing ALT | {d['empty_alt']} empty ALT\n"
      f"- Links: {d['internal_links']} internal | {d['external_links']} external | {d['nofollow_links']} nofollow | {d['sponsored_links']} sponsored | {d['ugc_links']} UGC\n\n"
      "[2. STRUCTURED DATA & ENTITY SIGNALS]\n"
      f"- Detected JSON-LD Types: {', '.join(schema['types']) or 'None'}\n- Invalid JSON-LD Blocks: {schema['invalid_jsonld_blocks']}\n"
      f"- Structured Entity Signals: {', '.join(entities['structured_entity_signals']) or 'None'}\n- Note: {entities['note']}\n\n"
      "[3. ANSWER / CONTENT STRUCTURE SIGNALS]\n"
      f"- Question-style Headings: {len(geo['question_headings'])}\n{questions}\n- Lists: {content['lists']}\n- Tables: {content['tables']}\n- Blockquotes: {content['blockquotes']}\n"
      f"- Quantitative / Pricing Pattern Mentions: {geo['quantitative_pattern_mentions']}\n- Note: {geo['limitations']}\n\n"
      f"[4. HEADING HIERARCHY]\n{headings}\n\n[5. HEADING HIERARCHY WARNINGS]\n{hierarchy}\n\n"
      f"[6. RECOMMENDATIONS]\n{build_recommendations(d)}\n\n[7. AUDIT LIMITATIONS]\n"
      "- This audit parses returned HTML; JavaScript-rendered content may be absent.\n"
      "- It does not verify Google indexing, rankings, backlink authority, factual claims, or actual AI citations.\n"
      "- Core Web Vitals are not measured. Use CrUX/PageSpeed Insights or Lighthouse for performance data.\n"
      "- Validate structured data separately with Google's Rich Results Test and Search Console.")
