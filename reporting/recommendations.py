from analyzers.advanced_seo import analyze_advanced_seo
def build_recommendations(data:dict)->str:
    items=analyze_advanced_seo(data)
    return "\n".join(f"- {x}" for x in items) if items else "No findings from the implemented checks. This is not a guarantee of SEO quality."
