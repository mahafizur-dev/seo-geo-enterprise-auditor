def analyze_geo_signals(data: dict) -> dict:
    return {"question_headings":data.get("question_headings",[]),"lists":data.get("lists_count",0),"tables":data.get("tables_count",0),"quantitative_pattern_mentions":data.get("stats_mentions",0),"limitations":"Structural signals only. They do not measure factual accuracy, AI citation likelihood, or actual AI citations."}
