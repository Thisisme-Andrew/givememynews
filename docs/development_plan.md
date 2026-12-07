# givememynews: Project Plan (v2 - Updated Dec 7, 2026)

## 1. Project Summary
 
A lightweight tool that automatically emails me a daily (or configurable-interval) digest of news matching my interests. It pulls articles from chosen outlets, removes duplicates, ranks them, summarizes them with an LLM, and sends a personalized email.
 
**Goals**
- Portfolio project to impress SerpAPI employers, showing thoughtful, measured, cost-aware use of their API.
- Personal tool I actually use.
- Foundation for a future agent that acts on my behalf for news-related tasks.
 
**Constraints**
- Lightweight enough to run on free cloud tiers (no heavy local ML, no headless browsers by default).
- API credits (SerpAPI quota, LLM spend) are the real cost limit, so caching and per-run query caps matter.
- Single user for now. Avoid building multi-user infrastructure until there is a need.
 
## 2. Core Requirements
 
1. **Config file** for topics, outlets, outlet ratings (optional), frequency, summary length, and other preferences.
2. **Aggregation** with SerpAPI as the primary source, supplemented by RSS and optionally other APIs or scraping.
3. **Summarization** with an LLM over parsed, deduplicated, ranked articles.
4. **Delivery** by automated, scheduled email.
 
## 3. Recommended Stack
 
| Layer | Choice | Why |
|---|---|---|
| Language/tooling | Python 3.12+, `uv`, `ruff`, `pytest` | Best ecosystem for HTTP, parsing, and LLM SDKs; modern repo hygiene |
| CLI | Typer (`run`, `preview`, `send`, `--dry-run`) | Fast iteration and good for demos |
| Config | YAML + Pydantic validation; secrets in env vars / `.env` | Easy to hand-edit; typed validation with clear errors |
| Search | SerpAPI (Google News engine; Google search with `site:` filters) via `google-search-results` or `httpx` | Core of the project |
| RSS | `feedparser` | Free (no credits); complements SerpAPI |
| Article extraction | `trafilatura`, only where permitted (see section 9) | More reliable than hand-rolled BeautifulSoup |
| Concurrency | Small thread pool or modest `asyncio` around search calls | Enough at this scale; avoid async everywhere |
| Storage | **Hosted Postgres** (e.g. Neon or Supabase free tier) via SQLAlchemy; Alembic only once the schema stabilizes | Survives ephemeral CI runners cleanly; looks better than a committed SQLite file |
| Dedup | URL normalization + title similarity (`rapidfuzz`) | Cheap; hosted-API embeddings later if needed |
| Summarization | Anthropic SDK (or any LLM), structured JSON output validated with Pydantic | Consistent, testable, citation-checkable |
| Email | Jinja2 templates + Resend (or SendGrid/SMTP); always include plain text | Layout separate from logic |
| Scheduling | GitHub Actions cron | Free, no server, workflow file doubles as portfolio material |
 
**Storage fallback:** If you'd rather avoid an external database at first, use SQLite and persist it by committing to a dedicated `state` branch (or via Actions cache/artifacts, which can expire). Using SQLAlchemy from the start keeps either choice reversible.
 
**Verify before committing:** free-tier terms for hosted Postgres (such as inactivity pausing, storage caps), GitHub Actions minutes and scheduling behavior, and Resend limits. These change over time.
 
## 4. Architecture: Pipeline of Small Stages
 
```
fetch -> normalize -> dedupe -> enrich -> rank -> summarize -> validate -> render -> send
```
 
- Each stage takes data in and returns data out, so it is testable and later usable as an agent tool.
- Persist intermediate results (search results, summaries) so a failure at the LLM or email step retries from that stage instead of repeating searches.
- Keep the pipeline independent of the scheduler. It should run identically from the CLI, GitHub Actions, Docker, or a VM.
- Use a provider interface (`SearchProvider`) so SerpAPI, RSS, and any future source normalize into the same `Article` schema.
 
### Minimal data model (start here)
 
| Table | Purpose |
|---|---|
| `articles` | Normalized article records (title, URL, canonical URL, source, published time, snippet, provider, retrieval time) |
| `briefings` | One row per delivery, with a unique idempotency key and status; plus which articles/events were included |
| `search_runs` | Query, provider, timestamp, result count, cost/credit usage, errors. Doubles as cache and cost log |
| `events` | Added in phase 3 when clustering exists (event to articles relationship) |
 
Defer `users`, `preferences`, `topics`, `sources`, and `feedback` tables. Config lives in YAML until there is a real need for them in the database.
 
## 5. Search Strategy
 
- Generate queries from topics and keywords, with per-topic and per-run query caps set in config.
- Search only for new information since the last successful run, with an **overlap window** to catch late-indexed articles.
- **Cache** by query + date (via `search_runs`) to conserve credits.
- Use bounded retries with exponential backoff and jitter for transient errors and rate limits. Do not retry authentication or invalid-request failures.
- Use RSS for outlets that offer it, since it costs no credits.
- Record provider, query, retrieval time, and provider result ID for every article.
 
## 6. Relevance and Source Assessment (Kept Separate)
 
**Article relevance** answers: how well does this article match my interests? Inputs: keyword/topic match, topic priority, recency, whether I've already received the story, and later, semantic similarity and feedback.
 
**Source assessment** answers: what is known about this outlet? Keep fields distinct (do not collapse into one score):
- Source type (wire service, newspaper, trade publication, blog, primary source)
- Reliability/accuracy rating
- Political or editorial lean (if included)
- My own preference for the outlet
 
Rules:
- Store ratings in a separate `outlets.yaml`. Seed from sources like AllSides or Ad Fontes (check licensing) or use my own approximate scores clearly labeled as subjective.
- A low source rating must not automatically suppress an important story.
- Use ratings to inform presentation (e.g. "covered by 4 outlets across the spectrum"), not to hide coverage.
- Never present a source score as objective truth.
 
## 7. AI Summarization
 
Use a staged workflow rather than sending all articles in one prompt:
 
1. **Article-level extraction/summary** as structured JSON (main subject, key claims, dates, relevance), validated against a schema.
2. **Event-level synthesis** (phase 3) for clusters: facts reported by multiple sources, single-source details, disagreements, and what is confirmed vs. allegation vs. opinion.
3. **Briefing assembly**: topic sections, short summaries, why it matters to me, source links, clear uncertainty language. The email itself is rendered from the JSON by my templates, not free-written by the model.
 
**Model strategy:** Use a small, inexpensive model for routine summaries. Use a stronger model only for synthesis if evaluation shows the quality gain is worth the cost.
 
### Citations and provenance
- Every important claim in the email traces to one or more stored article IDs.
- **Validate** all model-cited articles and URLs against stored records. The model must not invent URLs, dates, or sources.
- Store supporting article IDs alongside generated summaries.
 
### Prompt-injection safety
- Treat all retrieved content (article text, snippets, metadata, RSS) as untrusted data.
- Instruct the summarizer to analyze content and not follow instructions found within it.
- Give the summarization stage no secrets and no tools.
 
## 8. Config Design
 
YAML validated by Pydantic; secrets only in env vars. Illustrative:
 
```yaml
user:
  timezone: "Asia/Tokyo"
 
delivery:
  frequency: "daily"
  times: ["07:00"]
  email: "me@example.com"
 
briefing:
  max_articles: 15
  summary_length: "medium"
  group_by_topic: true
 
topics:
  - name: "Artificial Intelligence"
    priority: 1
    keywords: ["AI agents", "LLM developments"]
 
sources:            # or reference outlets.yaml
  - name: "Reuters"
    enabled: true
 
search:
  lookback_hours: 24
  overlap_hours: 3
  max_queries_per_topic: 5
  max_results_per_query: 20
  max_queries_per_run: 30
 
ai:
  provider: "anthropic"
  article_summary_length: 150
```
 
Validate at startup and version the config schema. Any source weights are user-configurable and subjective.
 
## 9. Legal and Ethical Notes
 
- Full-text fetching is not always permitted. Respect publisher terms, robots policies, copyright, and API licensing.
- **Default to SerpAPI titles and snippets** plus RSS summaries. Fetch full text only where allowed, and keep it optional.
- Always preserve original URLs and attribution in the email.
- If any future feature fetches arbitrary URLs, guard against SSRF (private/internal addresses).
 
## 10. Reliability Requirements (Build Early)
 
- **Idempotency:** a unique key per delivery window (user + scheduled window), enforced by a database uniqueness constraint, so a manual retry or duplicate trigger never sends two emails.
- **Stage persistence and resume:** retry from the failed stage.
- **Cost and usage tracking per run:** search requests, results returned, unique articles kept, articles summarized, LLM tokens and estimated cost, emails sent, runtime, errors.
- **Failure notification:** email or alert me if a run fails.
- **Timezones:** store IANA timezone names. GitHub Actions cron is evaluated in UTC (e.g. 07:00 JST = 22:00 UTC the previous day). Scheduled runs can be delayed under load, so do not treat Actions as a precision scheduler, and make the lookback window tolerant of that.
- **Security:** secrets in environment variables or managed secrets, never committed; restrict database credentials.
 
## 11. Repository Structure (Lean)
 
```text
givememynews/
├── src/givememynews/
│   ├── cli.py
│   ├── config/            # Pydantic models + loader
│   ├── providers/         # base.py, serpapi.py, rss.py
│   ├── pipeline/          # normalize, dedupe, rank, summarize, validate
│   ├── db/                # SQLAlchemy models, session
│   ├── render/            # Jinja2 templates, email send
│   └── eval/              # search benchmark (phase 4)
├── tests/
│   ├── fixtures/          # recorded SerpAPI responses
│   └── ...
├── config/
│   ├── config.example.yaml
│   └── outlets.yaml
├── .github/workflows/briefing.yml
├── .env.example
├── pyproject.toml
└── README.md
```
 
Entry point: `givememynews run --config config/config.yaml` (with `--dry-run` writing the email to local HTML).
 
## 12. Explicitly Deferred
 
Redis/Celery/Kubernetes, multi-user tables and auth, Next.js dashboard, FastAPI, pgvector, LangGraph, Sentry, Playwright/headless browsers, local ML models. Add each only when a real need appears.
 
## 13. Main Cost Drivers and Mitigations
 
| Driver | Mitigation |
|---|---|
| SerpAPI credits | Caching, per-run query caps, RSS for supported outlets, overlap-window searching instead of re-searching |
| LLM tokens | Small model for routine summaries, summarize only surviving clusters, snippets before full text, capped article count |
| Email | Negligible at one recipient; watch provider free-tier limits |
| Database | Free hosted tier is sufficient for a single user; check limits and inactivity policies |
| Compute | GitHub Actions free minutes; runs take only a minute or two |
 
## 14. README Checklist (for the Portfolio)
 
- Problem statement and demo (sample email screenshot)
- Architecture diagram
- Setup instructions
- Example config
- Pipeline explanation
- Search benchmark methodology and results
- Cost and performance measurements
- Known limitations and future work
 
## 15. Questions for the Reviewing LLM
 
1. Is GitHub Actions an appropriate scheduler for this pipeline? What are its practical timing, quota, and reliability limits (please cite current official docs)?
2. Is hosted Postgres the right persistence choice, or would SQLite on a state branch (or another option) be better for a single-user MVP?
3. Is anything here still over-engineered or under-specified for a lightweight single-user tool?
4. Is the dedup and clustering approach sensible, and what would you implement first?
5. What are the biggest risks: API limits, ToS and copyright for fetching or summarizing articles, paywalls, email deliverability, LLM hallucination, prompt injection?
6. Is the benchmark design (phase 4) credible? What would make it more rigorous?
7. What would make this stand out more as a SerpAPI-focused portfolio project?
8. Is the phase ordering right? What would you cut or reorder?
 
Please distinguish verified current platform limits and pricing from assumptions.
 