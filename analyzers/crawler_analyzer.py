AI_CRAWLERS=("GPTBot","OAI-SearchBot","ChatGPT-User","ClaudeBot","Claude-SearchBot","PerplexityBot","Google-Extended","Bytespider")
def analyze_crawler_references(robots_text:str)->list[str]:
    return [line.strip() for line in robots_text.splitlines() if any(bot.lower() in line.lower() for bot in AI_CRAWLERS)]
