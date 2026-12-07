<h1 align="center">google-scholar-search</h1>

<p align="center"><b>An agent skill that searches Google Scholar and lists who cited a paper, through the SerpApi API.</b><br>
For Claude Code, Codex CLI, Gemini CLI and other agents that read <code>SKILL.md</code> skills. One Python file, standard library only.</p>

<p align="center">
  <a href="https://code.claude.com/docs/en/skills"><img src="https://img.shields.io/badge/Claude_Code-skill-1b1b19?style=flat-square&logo=claude&logoColor=white" alt="Claude Code skill"></a>
  <a href="#install-for-your-agent"><img src="https://img.shields.io/badge/Codex_CLI-skill-1b1b19?style=flat-square" alt="Codex CLI skill"></a>
  <a href="#install-for-your-agent"><img src="https://img.shields.io/badge/Gemini_CLI-skill-1b1b19?style=flat-square" alt="Gemini CLI skill"></a>
  <a href="https://agentskills.io"><img src="https://img.shields.io/badge/Agent_Skills-compatible-1b1b19?style=flat-square" alt="Agent Skills compatible"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-1b1b19?style=flat-square" alt="MIT license"></a>
  <a href="#requirements"><img src="https://img.shields.io/badge/python-%E2%89%A5%203.10-1b1b19?style=flat-square&logo=python&logoColor=white" alt="Python 3.10 or later"></a>
  <a href="#requirements"><img src="https://img.shields.io/badge/dependencies-0-1b1b19?style=flat-square" alt="No dependencies"></a>
  <a href="https://github.com/Kevinobote/google-scholar-search/actions/workflows/ci.yml"><img src="https://github.com/Kevinobote/google-scholar-search/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a>&emsp;
  <a href="#install-for-your-agent">Install for your agent</a>&emsp;
  <a href="#what-it-does">What it does</a>&emsp;
  <a href="#set-up-your-key">Set up your key</a>&emsp;
  <a href="#usage">Usage</a>&emsp;
  <a href="#how-it-works">How it works</a>&emsp;
  <a href="#limits">Limits</a>
</p>

<p align="center">
  <img src=".github/assets/hero.svg" width="900" alt="On the left: the command scholar_search.py cites with the title of the 2020 paper Dense Passage Retrieval for Open-Domain Question Answering. On the right: the result, 10,425 citing papers on Scholar with the first 20 fetched for 2 searches, six of them shown by year and title, written to scholar_cites.json.">
</p>

---

Google Scholar finds things the open indexes miss: workshop papers, theses, regional journals, preprints on personal pages. It has no official API, and scraping it means fighting CAPTCHAs and IP blocks. This skill takes the other road. It calls Google Scholar through [SerpApi](https://serpapi.com), a paid search API with a free tier of 250 searches a month, and gives your agent two jobs it can run on its own:

- **search**: keyword queries, 20 results a page, with year, authors, venue, citation count and any PDF link.
- **cites**: every paper that cites a given paper, which is the fastest way to check whether anyone has built on the work closest to yours.

It grew out of a real need: checking, before starting a project, whether anyone had already done it.

## Quick start

```sh
git clone https://github.com/Kevinobote/google-scholar-search.git
cd google-scholar-search
./install.sh          # Claude Code, plus the shared folder Codex and Gemini read
```

[Set up your key](#set-up-your-key), then ask your agent:

```text
Check Google Scholar for recent work on retrieval-augmented generation evaluation, and list who cites the most relevant paper.
```

## Install for your agent

The skill is a plain [Agent Skills](https://agentskills.io) folder, so every agent below reads the same files. `install.sh` copies it into the right place. Add `--link` to symlink instead, so a `git pull` updates it.

| Agent | Command | Installs to |
|---|---|---|
| Claude Code | `./install.sh claude` | `~/.claude/skills/` |
| Codex CLI | `./install.sh codex` | `~/.agents/skills/` |
| Gemini CLI | `./install.sh agents` or `./install.sh gemini` | `~/.agents/skills/` or `~/.gemini/skills/` |
| OpenCode, Cursor and other Agent Skills clients | `./install.sh agents` | `~/.agents/skills/` |
| All of the above | `./install.sh all` | `~/.claude/skills/` and `~/.agents/skills/` |

Install Gemini CLI into one folder only, not both, so it does not see the skill twice. To remove the skill, run `./install.sh --uninstall all gemini`.

Prefer to do it by hand? Copy `skills/google-scholar-search` into any folder from the table. The [skills CLI](https://github.com/vercel-labs/skills) also works: `npx skills add Kevinobote/google-scholar-search -g`.

Then ask in your agent's own words. In Codex, for example:

```sh
codex "Use the google-scholar-search skill to find who cites 'Dense Passage Retrieval for Open-Domain Question Answering'."
```

Codex runs commands in a sandbox. If the search fails with a network error, allow network access for that session (for example `codex -c sandbox_workspace_write.network_access=true`).

**Tested:** Claude Code, and Codex CLI 0.172, where it found the skill on its own and ran a full search. Gemini CLI reads the same format but has not been tested yet. Reports are welcome.

## What it does

| | |
|---|---|
| **No scraping** | Every request goes to SerpApi's Google Scholar endpoint. Nothing touches scholar.google.com, and the skill tells the agent never to route around a CAPTCHA. |
| **A hard budget** | Each run stops at `--max-searches` (default 10) and refuses to start if your account would drop below `--reserve` (default 20). |
| **Free repeats** | Responses are cached in `~/.cache/google-scholar-search/`. Running the same query again costs nothing. |
| **Audit-ready output** | `--out` writes JSON with the query, the total hit count and one row per paper, so a literature review can show exactly what was searched. |
| **A quiet key** | The key is read from the environment or a private file. It is never printed, logged or written to results, and error messages strip it. |

An example of the output, trimmed from a real run, is in [`examples/cited-by-example.json`](examples/cited-by-example.json).

## Set up your key

1. Create a free account at [serpapi.com](https://serpapi.com) and copy your API key from the dashboard.
2. Save it in a file only you can read. Typing is hidden, so the key never appears on screen or in your shell history:

   ```sh
   read -rs -p "Paste SerpApi key: " K; echo
   mkdir -p ~/.config/serpapi
   printf 'export SERPAPI_API_KEY=%q\n' "$K" > ~/.config/serpapi/env
   chmod 600 ~/.config/serpapi/env
   unset K
   ```

3. Check that it works. The quota call is free:

   ```sh
   python3 ~/.claude/skills/google-scholar-search/scripts/scholar_search.py quota
   ```

   (Use `~/.agents/skills/...` or `~/.gemini/skills/...` if you installed there.)

The script reads `SERPAPI_API_KEY` from the environment first, then from `~/.config/serpapi/env`. Set `SERPAPI_ENV_FILE` to use a different file. Do not paste the key into a chat with any agent.

## Usage

Your agent runs these for you; they also work by hand. Adjust the path if you installed somewhere other than `~/.claude/skills/`.

```sh
S=~/.claude/skills/google-scholar-search/scripts/scholar_search.py

# Remaining searches this month (free)
python3 $S quota

# Two queries, one page each, results saved for your audit
python3 $S search '"retrieval-augmented generation" evaluation' '"dense retrieval" low-resource' \
  --max-searches 2 --out scholar_audit.json

# Everyone who cites a paper, two pages deep
python3 $S cites --title "Dense Passage Retrieval for Open-Domain Question Answering" \
  --pages 2 --max-searches 3 --out scholar_cites.json
```

| Option | Default | What it does |
|---|---|---|
| `--pages N` | 1 | Pages of 20 results per query. Each page is one search. |
| `--year-low`, `--year-high` | none | Restrict publication years. |
| `--max-searches N` | 10 | Hard cap on paid searches in this run. |
| `--reserve N` | 20 | Refuse to run if fewer searches than this remain. |
| `--show N` | 10 | Rows printed per query. The JSON always has every row. |
| `--refresh` | off | Ignore the cache and search again. |

## How it works

<p align="center">
  <img src=".github/assets/how-it-works.svg" width="900" alt="A flow from left to right: your query, then the budget gate, then the local cache, then SerpApi Google Scholar at one search per page, then a JSON file. A dashed path from the cache to the JSON file shows that a cache hit is answered locally with no search spent.">
</p>

The skill itself is two files:

```
skills/google-scholar-search/
├── SKILL.md                 when the agent should use it, and the rules it follows
└── scripts/scholar_search.py   the search client
```

`SKILL.md` tells the agent to check the quota first, plan the number of searches, treat results as leads to verify (by DOI, Crossref or OpenAlex) before citing, and report what was searched and what it cost.

## Requirements

- Python 3.10 or later. No packages to install.
- A SerpApi account. The free plan gives 250 searches a month.

## Limits

- Google Scholar's own ranking decides what comes back. A query that returns 6,000 hits shows you the top 20 per page, not all of them.
- Author names are abbreviated the way Scholar abbreviates them (for example, `V Karpukhin`). Venue names are sometimes truncated with `…`.
- DOIs are filled in only when Scholar links straight to a DOI. Look the rest up by title.
- SerpApi is a third-party service with its own terms and pricing. Read them before heavy use.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

The tests run offline and need no key.

## Citing

GitHub shows a "Cite this repository" button (from `CITATION.cff`) with APA and BibTeX.

## License

MIT, see [LICENSE](LICENSE). Made by Kevin Obote.
