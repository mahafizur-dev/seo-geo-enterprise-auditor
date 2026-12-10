def analyze_content(data: dict) -> dict:
    return {"editorial_word_count":data.get("word_count",0),"headings":data.get("headings",[]),"question_headings":data.get("question_headings",[]),"lists":data.get("lists_count",0),"tables":data.get("tables_count",0),"blockquotes":data.get("blockquotes_count",0),"quantitative_pattern_mentions":data.get("stats_mentions",0)}
