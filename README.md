# SEO + GEO Enterprise Auditor (Modular MCP)

Modular refactor of the supplied `seo_geo_enterprise_auditor.py`. It retains the three original MCP tools and adds full website URL discovery:

1. `audit_seo_and_geo(url)`
2. `compare_seo_geo(my_url, competitor_url)`
3. `check_ai_crawler_policy(domain_url)`
4. `crawl_website(domain_url, max_pages=500, max_depth=10)` — discovers same-host URLs through internal links and XML sitemaps, respects robots.txt, and reports HTTP status/content type/depth.

## Requirements

- Windows 10/11
- Python 3.10+
- An MCP Python package that provides either the supplied `mcp.server.mcpserver.MCPServer` API or the standard `mcp.server.fastmcp.FastMCP` API.

Install dependencies using the same Python interpreter configured in your MCP client:

```powershell
& "C:/Users/LnG2509T0074/AppData/Local/Programs/Python/Python310/python.exe" -m pip install -r requirements.txt
```

## MCP client configuration

Extract this folder to `C:/Users/LnG2509T0074/Desktop/seo-mcp/seo-geo-enterprise-auditor/`, then configure:

```json
{
  "servers": {
    "seo-geo-pro": {
      "type": "stdio",
      "command": "C:/Users/LnG2509T0074/Desktop/seo-geo-enterprise-auditor/venv/Scripts/python.exe",
      "args": [
        "C:/Users/LnG2509T0074/Desktop/seo-geo-enterprise-auditor/run_server.py"
      ]
    }
  }
}
```

Restart the MCP client after saving the configuration. STDOUT is reserved for MCP protocol messages; Python logging goes to STDERR.

## Project layout

```text
seo-geo-enterprise-auditor/
├── run_server.py
├── requirements.txt
├── README.md
├── security/
│   ├── url_validator.py
│   ├── dns_resolver.py
│   └── ssrf_protection.py
├── crawler/
│   ├── http_client.py
│   ├── page_fetcher.py
│   ├── site_crawler.py
│   └── html_parser.py
├── analyzers/
│   ├── technical_seo.py
│   ├── advanced_seo.py
│   ├── geo_analyzer.py
│   ├── entity_analyzer.py
│   ├── schema_analyzer.py
│   ├── content_analyzer.py
│   ├── crawler_analyzer.py
│   ├── sitemap_analyzer.py
│   ├── performance_analyzer.py
│   └── robots_audit.py
├── comparison/
│   └── competitor_analyzer.py
├── reporting/
│   ├── audit_report.py
│   └── recommendations.py
├── mcp_server/
│   └── server.py
└── tests/
    ├── test_security.py
    ├── test_seo.py
    ├── test_geo.py
    └── test_mcp.py
```

## Security behavior

- Only HTTP/HTTPS on ports 80/443 is accepted.
- URL credentials, local/reserved hostnames, and non-public literal IPs are rejected.
- DNS is checked at connection time; mixed public/private DNS answers fail closed.
- DNS cache and environment proxy discovery are disabled.
- Redirects are followed manually and each destination is revalidated.
- TLS certificate validation remains enabled; response bodies are capped at 5 MiB.

## Audit scope and limitations

The audit parses returned HTML. It does not render JavaScript, verify Google indexing or rankings, measure backlink authority, establish factual accuracy, or measure actual AI citations. GEO outputs are observable structural signals, not citation predictions. Core Web Vitals are explicitly marked not measured; use Lighthouse, PageSpeed Insights, or CrUX for those measurements. The full website crawler follows same-host internal links and sitemap URLs, respects robots.txt, and has configurable page/depth limits. It does not render JavaScript, so client-rendered links may be missed; a capped crawl may not reach every URL.

## Tests

From the project directory:

```powershell
python -m unittest discover -s tests -v
```

If your existing Python 3.10 environment uses a custom MCP package exposing `MCPServer`, keep that installed package. If you use the standard MCP SDK, the server has a `FastMCP` fallback.

## Expanded SEO/GEO MCP toolset

The server registers 14 tools. The original four remain available; ten additional tools are registered in `mcp_server/server.py` and implemented in `analyzers/extended_tools.py`.

| MCP tool | What it does | External setup / scope |
|---|---|---|
| `audit_seo_and_geo` | Single-URL technical SEO, schema presence, content structure and GEO signals | HTML-based; no browser rendering |
| `compare_seo_geo` | Compare two URLs' observable page-level signals | One URL per side |
| `check_ai_crawler_policy` | Inspect robots.txt, llms.txt and sitemap.xml | Existing file audit |
| `crawl_website` | Discover same-host URLs from links and XML sitemaps | Bounded; obeys robots.txt |
| `google_search_console_performance` | Clicks, impressions, CTR and impression-weighted average position | Requires GSC API enabled, service-account JSON, and property access; set `GSC_SERVICE_ACCOUNT_FILE` or `GOOGLE_APPLICATION_CREDENTIALS` |
| `pagespeed_insights_audit` | Lighthouse category scores, lab metrics, and available CrUX field data | Uses public PSI API; optional `PAGESPEED_INSIGHTS_API_KEY` for quota |
| `validate_structured_data` | Parse JSON-LD and report syntax errors plus selected advisory property warnings | Not a replacement for Schema.org Validator / Google Rich Results Test |
| `check_broken_links` | Crawl discovered pages and check discovered internal/external links for HTTP errors | Bounded by `max_pages`; network and anti-bot restrictions can affect results |
| `analyze_keyword_coverage` | Keyword occurrence and placement in title, H1, subheadings and body | Supply comma/newline-separated `target_keywords`; otherwise top body terms are sampled |
| `analyze_content_gaps` | Compare two URLs' lexical terms and headings | Page-level comparison, not search-volume research |
| `analyze_internal_linking` | Count inlinks within crawl set, identify pages without inlinks, suggest lexical link candidates | Candidate suggestions require human relevance review |
| `audit_geo_content` | Inspect question headings, adjacent answer excerpts, structure and entity/schema signals | Structural audit; does not predict AI citations |
| `analyze_ai_crawlers` | Identify known AI crawler directives in robots.txt | Reports policy lines; cannot prove crawler access or identity |
| `generate_technical_seo_report` | Consolidate implemented technical findings across crawled pages | Does not fabricate GSC, PSI, or competitor data; those remain separate tools |

### Google Search Console configuration

1. Enable the Google Search Console API in a Google Cloud project.
2. Create a service account and download its JSON key securely.
3. Add the service-account email to the relevant Search Console property with suitable read access.
4. Set an environment variable before starting the MCP server:

```powershell
$env:GSC_SERVICE_ACCOUNT_FILE = "C:\secure\gsc-service-account.json"
```

Install the added dependencies with the same Python interpreter used by the MCP client:

```powershell
python -m pip install -r requirements.txt
```

Do not commit service-account keys or API keys to source control. GSC results are limited by the requested dimensions/row limit; the returned-row aggregates are not necessarily property-wide totals. Search Console average position is impression-weighted across returned rows.

### Engineering and interpretation notes

- No GSC clicks/impressions, PSI scores, or Core Web Vitals are invented when an API or credentials are missing.
- JSON-LD checks are intentionally described as partial local validation; Google rich-result eligibility has feature-specific rules.
- Keyword density is reported descriptively, not scored against a target density.
- Content-gap and internal-link suggestions are lexical heuristics, not proof of user intent or ranking opportunity.
- All crawls are bounded and reuse the project's SSRF-aware fetcher. JavaScript-rendered links are not discovered by the current crawler.
- The technical report consolidates checks that the code actually runs; it does not claim to include external integration outputs automatically.
