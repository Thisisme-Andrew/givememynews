## Problem
Every search currently spends SerpAPI credits, even for outlets that
publish free RSS feeds.

## Proposed approach
Use `feedparser` behind the `SearchProvider` interface.

## Done when
- [ ] Feeds listed in config are fetched
- [ ] Results use the common `Article` schema
- [ ] A broken feed logs an error without stopping the run
- [ ] Tests use a saved sample feed

## Out of scope
Full-text article extraction.