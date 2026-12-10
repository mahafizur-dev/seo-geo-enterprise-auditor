"""MCP STDIO server. STDOUT is reserved for the MCP protocol."""
import logging
from analyzers.technical_seo import analyze_url_data
from comparison.competitor_analyzer import compare_seo_geo as compare_pages
from analyzers.robots_audit import check_ai_crawler_policy as audit_crawler_files
from reporting.audit_report import format_audit_report
from crawler.site_crawler import crawl_website as run_website_crawl
from analyzers.extended_tools import (
    google_search_console, pagespeed_insights, schema_validation,
    broken_link_checker, keyword_analysis, content_gap_analysis,
    internal_linking_analysis, geo_content_audit, ai_crawler_analysis,
    technical_seo_report,
)

try:
    from mcp.server.mcpserver import MCPServer  # compatibility with the supplied server package
    mcp = MCPServer("SEO-GEO-Enterprise-Auditor")
except ImportError:
    from mcp.server.fastmcp import FastMCP
    mcp = FastMCP("SEO-GEO-Enterprise-Auditor")

@mcp.tool()
async def audit_seo_and_geo(url: str) -> str:
    """Audit one URL for technical SEO, structured data, content structure and GEO signals."""
    data=await analyze_url_data(url)
    if "error" in data:return f"AUDIT FAILED: {data['error']}"
    return format_audit_report(data)

@mcp.tool()
async def compare_seo_geo(my_url: str, competitor_url: str) -> str:
    """Compare observable page-level SEO and content signals for two URLs."""
    return await compare_pages(my_url,competitor_url)

@mcp.tool()
async def check_ai_crawler_policy(domain_url: str) -> str:
    """Inspect robots.txt, llms.txt and sitemap.xml for a domain."""
    return await audit_crawler_files(domain_url)

@mcp.tool()
async def crawl_website(domain_url: str, max_pages: int = 500, max_depth: int = 10) -> str:
    """Crawl a website and discover same-host URLs from internal links and XML sitemaps."""
    return await run_website_crawl(domain_url, max_pages, max_depth)

@mcp.tool()
async def google_search_console_performance(site_url: str, start_date: str, end_date: str, dimensions: str = "query,page", row_limit: int = 100) -> str:
    """Retrieve Search Console clicks, impressions, CTR and average position. Requires configured service-account access."""
    return await google_search_console(site_url, start_date, end_date, dimensions, row_limit)

@mcp.tool()
async def pagespeed_insights_audit(url: str, strategy: str = "mobile", api_key: str = "") -> str:
    """Fetch PageSpeed Insights Lighthouse scores, lab metrics and available CrUX field Core Web Vitals."""
    return await pagespeed_insights(url, strategy, api_key)

@mcp.tool()
async def validate_structured_data(url: str) -> str:
    """Check JSON-LD syntax and selected common schema-property warnings."""
    return await schema_validation(url)

@mcp.tool()
async def check_broken_links(domain_url: str, max_pages: int = 500) -> str:
    """Crawl a website and check discovered internal/external links for HTTP failures."""
    return await broken_link_checker(domain_url, max_pages)

@mcp.tool()
async def analyze_keyword_coverage(url: str, target_keywords: str = "") -> str:
    """Analyze keyword occurrences and placement in title, H1, subheadings and body."""
    return await keyword_analysis(url, target_keywords)

@mcp.tool()
async def analyze_content_gaps(my_url: str, competitor_url: str) -> str:
    """Compare page topics, heading coverage and lexical terms against one competitor URL."""
    return await content_gap_analysis(my_url, competitor_url)

@mcp.tool()
async def analyze_internal_linking(domain_url: str, max_pages: int = 500) -> str:
    """Measure discovered-page inlinks, identify pages with no inlinks and suggest contextual candidates."""
    return await internal_linking_analysis(domain_url, max_pages)

@mcp.tool()
async def audit_geo_content(url: str) -> str:
    """Audit answer-oriented content structure, question coverage and observable AI-friendly signals."""
    return await geo_content_audit(url)

@mcp.tool()
async def analyze_ai_crawlers(domain_url: str) -> str:
    """Analyze robots.txt directives matching known AI crawlers."""
    return await ai_crawler_analysis(domain_url)

@mcp.tool()
async def generate_technical_seo_report(domain_url: str, max_pages: int = 500) -> str:
    """Crawl and consolidate implemented technical SEO findings across a website."""
    return await technical_seo_report(domain_url, max_pages)

def run() -> None:
    logging.basicConfig(level=logging.INFO)
    mcp.run()
