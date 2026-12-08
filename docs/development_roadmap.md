# givememynews: Development Roadmap

A step-by-step build order for the project described in `development_plan.md`. The principle: get the smallest slice running end to end locally, then widen it. The scheduled digest stays a deterministic pipeline; an agent is a later layer on top.

**How to use this file:** work top to bottom, tick off the checkboxes, and don't start a phase until the previous one's "Done when" is true.

---

## Phase 0: Accounts and setup

- [ ] Sign up for SerpAPI; note the free monthly search quota and read the Google News engine docs
- [ ] Get an LLM API key (Anthropic or another provider)
- [ ] Defer Resend and hosted database accounts until Phase 2
- [ ] Verify current terms before relying on them: SerpAPI quota, GitHub Actions minutes and scheduling behavior, free Postgres tiers, Resend limits

**Done when:** you can make one manual SerpAPI call and one LLM call from a scratch script.

---

## Phase 1: Working core (local only)

### Step 1: Scaffold the repo
- [ ] `uv init`; add `ruff` and `pytest`
- [ ] Create the lean layout: `src/givememynews/{config,providers,pipeline,db,render}`, `tests/fixtures`, `config/`
- [ ] Add `.env.example`; add `.env` to `.gitignore` **before the first commit**
- [ ] Add a Typer CLI with a placeholder `givememynews run --dry-run`
- [ ] Start the README with a rough problem statement

### Step 2: Config schema
- [ ] Pydantic models for user, delivery, briefing, topics, sources, search limits, AI settings
- [ ] `config/config.example.yaml` with one topic and two or three outlets
- [ ] Loader fails with clear errors on invalid config
- [ ] Tests for valid and invalid configs

### Step 3: SerpAPI provider and Article schema
- [ ] Define the common `Article` model
- [ ] Implement `SearchProvider` interface and the SerpAPI provider (Google News engine)
- [ ] Run one real query and **save the raw JSON to `tests/fixtures/`**
- [ ] Inspect the real response before designing the normalizer
- [ ] From here on, develop against fixtures to avoid burning credits

### Step 4: Normalize and dedupe
- [ ] Canonicalize URLs and parse dates
- [ ] Dedupe by canonical URL, then by title similarity (`rapidfuzz`)
- [ ] Tests against the recorded fixture

### Step 5: Summarize with validated citations
- [ ] LLM call returning structured JSON validated by Pydantic
- [ ] Citation validator that rejects any article ID or URL not in the stored set
- [ ] System prompt treats article text as untrusted data; summarizer has no tools or secrets
- [ ] Cache LLM outputs locally while iterating
- [ ] Default to SerpAPI titles and snippets; no full-text fetching yet

### Step 6: Render the dry-run email
- [ ] Jinja2 HTML template and plain-text version
- [ ] `--dry-run` writes the email to a local HTML file
- [ ] Spend real time tuning prompts, summary length, and layout here

### Step 7: Local store, caching, idempotency
- [ ] SQLAlchemy with local SQLite: `articles`, `briefings`, `search_runs`
- [ ] `search_runs` doubles as query cache and cost log (query + date key)
- [ ] Unique idempotency key on `briefings` (user + delivery window)
- [ ] Per-run query cap from config
- [ ] Keep full article history and summaries with supporting article IDs (useful for the future agent)

**Done when:** a local run produces a good-looking dry-run email from real data, and rerunning the same window makes no repeat API calls.

---

## Phase 2: Automated delivery

- [ ] Add RSS provider (`feedparser`) for outlets that offer feeds
- [ ] Move to hosted Postgres (e.g. Neon or Supabase); keep SQLAlchemy so the switch is a config change. Fallback: SQLite persisted on a `state` branch
- [ ] Resend integration (HTML + plain text)
- [ ] Overlap window: search since the last successful run plus a few hours
- [ ] Bounded retries with exponential backoff and jitter; no retries on auth or invalid-request errors
- [ ] Persist stage results so failures resume from the failed stage
- [ ] GitHub Actions workflow: cron (remember UTC conversion) plus manual dispatch; secrets in repo secrets
- [ ] Failure notification (email or alert on a failed run)
- [ ] Basic per-run cost logging: searches, tokens, estimated spend, runtime, errors

**Done when:** a scheduled run sends exactly one email per window, and a manual retry never sends a duplicate.

---

## Phase 3: Intelligence layer

- [ ] Event clustering: title similarity plus time proximity first; hosted embeddings only if needed
- [ ] Event-level synthesis: agreed facts, single-source details, disagreements, confirmed vs. allegation vs. opinion
- [ ] `outlets.yaml` with source type, reliability, lean (if used), and personal preference as **separate fields**, labeled subjective
- [ ] "Covered by N outlets" presentation
- [ ] Low source ratings never suppress an important story
- [ ] Better relevance ranking (topic priority, recency, already-sent stories)

**Done when:** related coverage is grouped, repeats are avoided, and every claim is traceable to stored articles.

---

## Phase 4: Search-quality benchmark (portfolio centerpiece)

- [ ] Build a labeled set of about 50 queries across subjects (seed it from the queries you actually care about)
- [ ] Compare strategies: (A) exact keywords, (B) LLM-expanded queries, (C) queries informed by past interests and events, plus the incremental value of RSS
- [ ] Measure: precision (recall only where a labeled relevant set exists), duplicate rate, unique useful articles, latency, request volume, estimated cost
- [ ] Use the results to decide whether embeddings/pgvector are justified
- [ ] Publish methodology, results, and limitations in the README; don't claim more than the data supports

**Done when:** the README contains a reproducible benchmark with honest limitations.

---

## Phase 5: Agent layer (only after the core is reliable)

### Agent v0: read-only Q&A
- [ ] `givememynews chat` command using the Anthropic SDK tool-use loop (hand-written, no framework)
- [ ] Tools over stored data: `search_stored_articles`, `get_article`, `get_briefing_history`, `compare_sources`
- [ ] Answers carry citations validated against the database (reuse the Phase 1 validator)

### Agent v1: live research
- [ ] Budget-capped `search_news` that checks the `search_runs` cache first
- [ ] Per-session caps on tool calls, searches, and tokens
- [ ] Quarantine: raw article text goes to a tool-less summarizer; the agent loop sees only structured summaries

### Agent v2: feedback and preferences
- [ ] "More/less like this" feedback stored and used in ranking
- [ ] `update_preferences` proposes changes that require your approval
- [ ] Any side-effecting tool (send, write, config change) requires confirmation

### Later
- [ ] Proactive monitoring as a scheduled workflow (watch queries plus notification), not an autonomous agent
- [ ] Wrap stable tools in an MCP server
- [ ] Evaluate the agent: sensible tool choices, citation validity, calls and tokens per question, cost per useful article vs. fixed query strategies

**Done when:** you can ask questions about past coverage in a terminal, with validated citations and enforced budgets.

---

## Deferred until a real need appears

| Component | Add it when |
|---|---|
| FastAPI | You need an inbound endpoint: feedback links in emails, a dashboard backend, or a hosted chat |
| Dashboard | Editing YAML becomes annoying, or you want to share the tool |
| pgvector | The benchmark shows title similarity misses many duplicates, or archive search needs semantic matching |
| LangGraph | A multi-step agent workflow makes the plain loop hard to reason about |
| Redis/Celery/Kubernetes, multi-user auth, Sentry, headless browsers, local ML models | A concrete requirement demands them |

---

## Habits to keep throughout

- Commit after each step with small, readable commits; reviewers read the git history
- Write the README as you go, not at the end
- Track credit usage from day one (even a print statement), then promote it to proper cost logging
- Never commit keys; rotate any key that leaks
- Develop against recorded fixtures and cached LLM outputs to save credits
- Keep stages as plain functions with explicit inputs and outputs so they can become agent tools later
- Put caching, budgets, and citation validation in shared modules so the digest and the agent use the same code

---

## README checklist (for the portfolio)

- [ ] Problem statement and demo (sample email screenshot)
- [ ] Architecture diagram
- [ ] Setup instructions
- [ ] Example config
- [ ] Pipeline explanation
- [ ] Search benchmark methodology and results
- [ ] Cost and performance measurements
- [ ] Known limitations and future work
