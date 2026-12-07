---
name: google-scholar-search
description: This skill should be used when the user asks to "search Google Scholar", "check Google Scholar", "find who cited this paper", "run a Scholar check", "get Scholar cited-by", or needs Google Scholar coverage for a literature review or a prior-work / originality audit beyond OpenAlex, Crossref, arXiv or Semantic Scholar. Uses the SerpApi Google Scholar API with a per-run search budget and a local cache.
license: MIT
compatibility: Python 3.10+ and network access to serpapi.com. Works in Claude Code, Codex CLI, Gemini CLI and other Agent Skills clients.
metadata:
  author: Kevin Obote
  version: 0.2.0
  tags: [Research, Literature, Google Scholar, Search]
---

# Google Scholar Search (via SerpApi)

## Goal

Run Google Scholar keyword searches and "Cited by" lookups from a script, without scraping Google. Results come back as JSON (`query`, `hits`, `top[]` with `year`, `title`, `authors`, `venue`, `doi`, `oa_url`, `cited_by`, `cites_id`, `snippet`), ready to merge into a search audit.

The script is `scripts/scholar_search.py` in this skill's directory (written `<skill-dir>` below). It uses the Python standard library only.

## Boundaries

- **Only through SerpApi.** Never scrape scholar.google.com directly, never use `scholarly` with proxies, and never solve or route around CAPTCHAs or IP blocks.
- **Key handling.** The key is read from `SERPAPI_API_KEY`, or from `~/.config/serpapi/env` (override the path with `SERPAPI_ENV_FILE`). Never print, echo, log or paste it. If it is missing, point the user to the README's hidden-input setup; do not ask them to paste the key into the chat.
- **Quota.** The SerpApi free plan has 250 searches a month. Check `quota` first (free). Each page of 20 results costs one search. A `cites --title` lookup costs one extra search to find the paper. Cached repeats are free.
- **Discovery, not downloads.** Scholar results are leads. Verify metadata via Crossref or OpenAlex before citing, and fetch PDFs only from open-access links.

## Default workflow

1. Check the remaining searches:
   ```bash
   python3 <skill-dir>/scripts/scholar_search.py quota
   ```
2. Run the planned queries, with `--max-searches` set to the number planned:
   ```bash
   python3 <skill-dir>/scripts/scholar_search.py search \
     '"retrieval-augmented generation" evaluation' '"dense retrieval" low-resource' \
     --max-searches 2 --out scholar_audit.json
   ```
3. For prior-work audits, list who built on the closest precedent:
   ```bash
   python3 <skill-dir>/scripts/scholar_search.py cites \
     --title "Exact title of the closest prior paper" --pages 2 --max-searches 3 \
     --out scholar_cites.json
   ```
4. Read the titles and snippets and decide which hits are real precedents. Confirm doubtful ones from the abstract before reporting. Report the queries run, the hit counts and the searches spent.

## Options

- `--pages N`: pages of 20 results per query (default 1).
- `--year-low` / `--year-high`: restrict the publication years.
- `--max-searches N`: hard cap on paid searches this run (default 10).
- `--reserve N`: refuse to run if fewer than N searches remain (default 20).
- `--refresh`: ignore the local cache (`~/.cache/google-scholar-search/`, override with `SCHOLAR_CACHE_DIR`).
- `--show N`: rows printed per query (default 10).
