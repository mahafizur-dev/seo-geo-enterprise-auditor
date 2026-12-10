import json
import os
import unittest
from unittest.mock import patch
from analyzers.extended_tools import google_search_console, _tokens

class ExtendedToolTests(unittest.IsolatedAsyncioTestCase):
    async def test_gsc_without_credentials_returns_setup_not_fake_metrics(self):
        with patch.dict(os.environ, {}, clear=True):
            result=json.loads(await google_search_console("sc-domain:example.com","2026-01-01","2026-01-31"))
        self.assertIn("error", result)
        self.assertFalse(result["metrics_returned"])

    async def test_gsc_rejects_invalid_dates(self):
        result=json.loads(await google_search_console("sc-domain:example.com","yesterday","2026-01-31"))
        self.assertIn("error", result)

    def test_tokenizer_removes_common_stopwords(self):
        self.assertEqual(_tokens("The best AI support for customers"),["best","ai","support","customers"])

if __name__ == "__main__": unittest.main()
