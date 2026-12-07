"""Offline tests: no network, no API key needed."""
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "google-scholar-search" / "scripts" / "scholar_search.py"
spec = importlib.util.spec_from_file_location("scholar_search", SCRIPT)
ss = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ss)

RESULT = {
    "title": "Dense passage retrieval for open-domain question answering",
    "link": "https://aclanthology.org/2020.emnlp-main.550/",
    "result_id": "abc123",
    "snippet": "Dense representations for passage retrieval.",
    "publication_info": {"summary": "V Karpukhin, B Oğuz, S Min - Proceedings of EMNLP, 2020 - aclanthology.org"},
    "inline_links": {"cited_by": {"total": 25, "cites_id": "999"}},
    "resources": [{"file_format": "PDF", "link": "https://example.org/paper.pdf"}],
}


class ParseTests(unittest.TestCase):
    def test_fields(self):
        row = ss._parse(RESULT)
        self.assertEqual(row["year"], 2020)
        self.assertEqual(row["authors"], "V Karpukhin, B Oğuz, S Min")
        self.assertEqual(row["venue"], "Proceedings of EMNLP")
        self.assertEqual(row["cited_by"], 25)
        self.assertEqual(row["cites_id"], "999")
        self.assertEqual(row["oa_url"], "https://example.org/paper.pdf")

    def test_missing_fields(self):
        row = ss._parse({"title": "Untitled"})
        self.assertIsNone(row["year"])
        self.assertIsNone(row["cited_by"])
        self.assertIsNone(row["oa_url"])

    def test_doi_from_link(self):
        row = ss._parse({**RESULT, "link": "https://doi.org/10.18653/v1/2020.emnlp-main.550"})
        self.assertEqual(row["doi"], "10.18653/v1/2020.emnlp-main.550")


class BudgetAndCacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cache = mock.patch.object(ss, "CACHE_DIR", Path(self.tmp.name))
        self.cache.start()
        self.sleep = mock.patch.object(ss.time, "sleep")
        self.sleep.start()

    def tearDown(self):
        self.cache.stop()
        self.sleep.stop()
        self.tmp.cleanup()

    def test_budget_cap_exits(self):
        b = ss.Budget(1)
        b.take()
        with self.assertRaises(SystemExit):
            b.take()

    def test_cache_makes_repeats_free(self):
        fake = {"organic_results": [RESULT], "search_information": {"total_results": 1}}
        with mock.patch.object(ss, "_get", return_value=dict(fake)) as get:
            b = ss.Budget(5)
            first = ss.run_query({"q": "x"}, 1, b, refresh=False)
            second = ss.run_query({"q": "x"}, 1, b, refresh=False)
        self.assertEqual(get.call_count, 1)
        self.assertEqual(b.used, 1)
        self.assertEqual(first, second)
        self.assertEqual(first["hits"], 1)

    def test_missing_key_exits_without_leaking(self):
        env = {k: v for k, v in os.environ.items() if k != "SERPAPI_API_KEY"}
        env["SERPAPI_ENV_FILE"] = str(Path(self.tmp.name) / "absent")
        with mock.patch.dict(os.environ, env, clear=True), self.assertRaises(SystemExit) as cm:
            ss._key()
        self.assertIn("SERPAPI_API_KEY is not set", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
