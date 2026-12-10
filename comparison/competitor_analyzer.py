import asyncio
from analyzers.technical_seo import analyze_url_data
METRICS=(("HTTP Status","status_code"),("Title Length","title_length"),("Meta Description Length","meta_description_length"),("Editorial Word Count","word_count"),("H1 Count","h1_count"),("Question-style Headings","question_headings_count"),("Heading Hierarchy Issues","heading_hierarchy_issues"),("Internal Links","internal_links"),("External Links","external_links"),("Nofollow Links","nofollow_links"),("Total Images","total_images"),("Missing ALT","missing_alt"),("Empty ALT","empty_alt"),("Lists","lists_count"),("Tables","tables_count"),("Quantitative Pattern Mentions","stats_mentions"),("Invalid JSON-LD Blocks","invalid_jsonld_blocks"))
async def compare_seo_geo(my_url:str,competitor_url:str)->str:
    mine,other=await asyncio.gather(analyze_url_data(my_url),analyze_url_data(competitor_url))
    if "error" in mine:return f"Your URL Error: {mine['error']}"
    if "error" in other:return f"Competitor URL Error: {other['error']}"
    lines=["=== SEO + GEO TECHNICAL COMPARISON ===",f"Your Page: {mine['final_url']}",f"Competitor: {other['final_url']}","",f"{'Metric':34} | {'Your Page':24} | Competitor","-"*90]
    for label,key in METRICS:
        a,b=mine[key],other[key]; a=len(a) if isinstance(a,list) else a; b=len(b) if isinstance(b,list) else b
        lines.append(f"{label:34} | {str(a):24} | {b}")
    lines += ["",f"Your JSON-LD Types: {', '.join(mine['schema_types']) or 'None'}",f"Competitor JSON-LD Types: {', '.join(other['schema_types']) or 'None'}","","Comparison note: These are observed page-level technical/content signals. They do not establish ranking position or AI citations."]
    return "\n".join(lines)
