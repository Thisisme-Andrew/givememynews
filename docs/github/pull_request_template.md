# PR Guide: givememynews

## Title format

`type(scope)!: short summary`

The scope and `!` (breaking change) are optional.

## Title Types

| Type | Use for | Example |
|---|---|---|
| `feat` | New behavior | `feat(rss): add RSS provider` |
| `fix` | Bug fix | `fix(email): prevent duplicate sends` |
| `docs` | Documentation only | `docs: add setup instructions` |
| `test` | Adding or fixing tests | `test(search): add SerpAPI fixtures` |
| `refactor` | Restructuring, same behavior | `refactor(pipeline): split dedupe from normalize` |
| `perf` | Speed or cost improvement | `perf(summarize): skip summarized articles` |
| `style` | Formatting only | `style: apply ruff format` |
| `build` | Dependencies and packaging | `build(deps): bump feedparser` |
| `ci` | Workflows and checks | `ci: run tests on pull requests` |
| `chore` | Other maintenance | `chore: update .gitignore` |
| `revert` | Undoing an earlier change | `revert: remove query caching` |


## Description Template:
### What (Required)

### Why (Required)

### How I tested it (Required)

-
-

### Changes (Required)

### Checklist (Required)

- [ ] 
- [ ] 
- [ ] 

### Impact (Optional)

- 
- 

### Tradeoffs and follow-ups (Optional)


## Example of a good PR

The details are illustrative. Report only what you actually ran and saw.

**Title Example:**   `feat(search): cache SerpAPI results by query and date`

**Description Example:**

```
### What (Required)

Stores each SerpAPI response in `search_runs` and reuses it when the same query runs again on the same date.

### Why (Required)

Rerunning the pipeline during development spends credits on identical searches.

Closes #14

### How I tested it (Required)

- `uv run ruff check .` and `uv run pytest` passed
- Ran `givememynews run --dry-run` twice; the second run made no SerpAPI calls

### Changes (Required)

- Add a cache lookup before calling SerpAPI
- Record cache hits and errors in `search_runs`
- Add a `--no-cache` flag to `run`

### Checklist (Required)

- [ ] Lint and tests pass
- [ ] Docs and example config updated if needed
- [ ] No secrets or personal data in code, fixtures or logs

### Impact (Optional)

- **Database schema:** adds a `response_json` column to `search_runs`
- **SerpAPI credits:** same-day reruns use no extra credits for cached queries

### Tradeoffs and follow-ups (Optional)

Cached reruns miss articles published later in the day. `--no-cache` covers this for now.
```