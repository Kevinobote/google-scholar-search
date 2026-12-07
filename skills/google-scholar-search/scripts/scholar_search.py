#!/usr/bin/env python3
"""Google Scholar search via the SerpApi API (no scraping, no CAPTCHA handling).

Subcommands:
  quota                         show remaining SerpApi searches (free; not counted)
  search QUERY [...]            run one or more Scholar queries
  cites  --title T | --cites-id ID   list papers citing a given paper

Results are cached locally, so repeating a query costs nothing. Every run has a
hard cap on paid searches (--max-searches) and refuses to start if the account
would drop below a reserve (--reserve). The API key is read from the
SERPAPI_API_KEY environment variable and is never printed or written to disk.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

API = "https://serpapi.com/search.json"
ACCOUNT = "https://serpapi.com/account.json"
CACHE_DIR = Path(os.environ.get("SCHOLAR_CACHE_DIR", Path.home() / ".cache" / "google-scholar-search"))
UA = "google-scholar-search-skill/0.1"


class Budget:
    """Counts paid (non-cached) API calls and enforces the per-run cap."""

    def __init__(self, max_searches: int) -> None:
        self.max = max_searches
        self.used = 0

    def take(self) -> None:
        if self.used >= self.max:
            sys.exit(f"Stopped: per-run cap of {self.max} paid searches reached. Rerun with a higher --max-searches if intended.")
        self.used += 1


def _key() -> str:
    key = os.environ.get("SERPAPI_API_KEY", "")
    if not key:
        env = Path(os.environ.get("SERPAPI_ENV_FILE", Path.home() / ".config" / "serpapi" / "env"))
        if env.exists():
            m = re.search(r"SERPAPI_API_KEY=['\"]?([^'\"\s]+)", env.read_text())
            key = m.group(1) if m else ""
    if not key:
        sys.exit("SERPAPI_API_KEY is not set. Export it, or save it in ~/.config/serpapi/env "
                 "(see the README). Never paste the key into a chat.")
    return key


def _get(url: str, params: dict[str, Any]) -> dict[str, Any]:
    full = url + "?" + urllib.parse.urlencode({**params, "api_key": _key()})
    req = urllib.request.Request(full, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:  # scrub the URL (contains the key) from the message
        body = e.read().decode("utf-8", "replace")[:300]
        sys.exit(f"SerpApi HTTP {e.code}: {body}")
    except urllib.error.URLError as e:
        sys.exit(f"Network error: {e.reason}")


def quota() -> dict[str, Any]:
    d = _get(ACCOUNT, {})
    return {k: d.get(k) for k in ("plan_name", "searches_per_month", "this_month_usage", "total_searches_left")}


def _cached_call(params: dict[str, Any], budget: Budget, refresh: bool) -> dict[str, Any]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()[:20]
    path = CACHE_DIR / f"{h}.json"
    if path.exists() and not refresh:
        return json.loads(path.read_text())
    budget.take()
    data = _get(API, {"engine": "google_scholar", "hl": "en", **params})
    if ("error" in data and not data.get("organic_results")
            and "hasn't returned any results" not in str(data["error"])):
        sys.exit(f"SerpApi error: {data['error']}")
    data.pop("search_metadata", None)  # contains URLs with request ids; not needed
    data.pop("search_parameters", None)
    path.write_text(json.dumps(data))
    time.sleep(0.5)
    return data


def _parse(r: dict[str, Any]) -> dict[str, Any]:
    pub = r.get("publication_info") or {}
    summary = pub.get("summary", "")
    years = re.findall(r"\b(19[5-9]\d|20[0-4]\d)\b", summary)
    parts = [p.strip() for p in summary.split(" - ")]
    authors = parts[0] if parts else ""
    venue = re.sub(r",?\s*(19|20)\d\d$", "", parts[1]).strip() if len(parts) > 1 else ""
    links = r.get("inline_links") or {}
    cited = links.get("cited_by") or {}
    pdf = next((x.get("link") for x in r.get("resources") or [] if (x.get("file_format") or "").upper() == "PDF"), None)
    doi = re.search(r"10\.\d{4,9}/[^\s?#]+", r.get("link") or "")
    return {
        "year": int(years[-1]) if years else None,
        "title": r.get("title"),
        "authors": authors,
        "venue": venue,
        "link": r.get("link"),
        "doi": doi.group(0) if doi else None,
        "oa_url": pdf,
        "cited_by": cited.get("total"),
        "cites_id": cited.get("cites_id"),
        "result_id": r.get("result_id"),
        "snippet": r.get("snippet"),
    }


def run_query(params: dict[str, Any], pages: int, budget: Budget, refresh: bool) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    total = None
    for page in range(pages):
        d = _cached_call({**params, "num": 20, "start": page * 20}, budget, refresh)
        total = total if total is not None else (d.get("search_information") or {}).get("total_results")
        res = d.get("organic_results") or []
        rows.extend(_parse(r) for r in res)
        if len(res) < 20:
            break
    return {"hits": total, "top": rows}


def _print(label: str, block: dict[str, Any], show: int) -> None:
    print(f"## {label} | hits: {block['hits']}")
    for w in block["top"][:show]:
        title = (w["title"] or "")[:95]
        print(f"   {w['year']} | {title} | {w['authors'][:60]} | {w['venue'][:50]} "
              f"| cited {w['cited_by']} | PDF:{w['oa_url']}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("quota")
    for name in ("search", "cites"):
        p = sub.add_parser(name)
        if name == "search":
            p.add_argument("queries", nargs="+")
        else:
            g = p.add_mutually_exclusive_group(required=True)
            g.add_argument("--title", help="exact title of the cited paper (costs one extra search)")
            g.add_argument("--cites-id", help="Scholar cites_id from an earlier result")
        p.add_argument("--pages", type=int, default=1, help="pages of 20 results per query (default 1)")
        p.add_argument("--year-low", type=int)
        p.add_argument("--year-high", type=int)
        p.add_argument("--max-searches", type=int, default=10, help="hard cap on paid searches this run")
        p.add_argument("--reserve", type=int, default=20, help="refuse to run if fewer searches than this remain")
        p.add_argument("--out", help="write results as JSON to this path")
        p.add_argument("--show", type=int, default=10, help="rows to print per query")
        p.add_argument("--refresh", action="store_true", help="ignore the local cache")
    a = ap.parse_args()

    if a.cmd == "quota":
        print(json.dumps(quota(), indent=1))
        return

    left = quota().get("total_searches_left") or 0
    if left < a.reserve:
        sys.exit(f"Only {left} searches left (reserve {a.reserve}). Not running.")
    budget = Budget(a.max_searches)
    years = {k: v for k, v in (("as_ylo", a.year_low), ("as_yhi", a.year_high)) if v}
    out: list[dict[str, Any]] = []

    if a.cmd == "search":
        for q in a.queries:
            block = run_query({"q": q, **years}, a.pages, budget, a.refresh)
            _print(q, block, a.show)
            out.append({"query": q, "engine": "google_scholar", **block})
    else:
        cites_id: str | None = a.cites_id
        label = cites_id
        if a.title:
            hit = run_query({"q": f'"{a.title}"'}, 1, budget, a.refresh)["top"]
            if not hit or not hit[0].get("cites_id"):
                sys.exit("Paper not found on Scholar, or it has no citations.")
            cites_id, label = hit[0]["cites_id"], hit[0]["title"]
            print(f"Cited paper: {label} (cited by {hit[0]['cited_by']})")
        block = run_query({"cites": cites_id, **years}, a.pages, budget, a.refresh)
        _print(f"cited by: {label}", block, a.show)
        out.append({"query": f"cites:{label}", "engine": "google_scholar_cites", "cites_id": cites_id, **block})

    if a.out:
        Path(a.out).write_text(json.dumps(out, indent=1))
    print(f"\nPaid searches this run: {budget.used} (cached repeats are free).")


if __name__ == "__main__":
    main()
