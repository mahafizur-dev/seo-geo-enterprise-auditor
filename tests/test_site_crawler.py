import unittest
from crawler.site_crawler import _normalize_url, _same_host

class SiteCrawlerTests(unittest.TestCase):
    def test_normalize_removes_fragment(self):
        self.assertEqual(_normalize_url("https://example.com/a#top"), "https://example.com/a")
    def test_rejects_non_http(self):
        self.assertIsNone(_normalize_url("ftp://example.com/a"))
    def test_same_host_scope(self):
        self.assertTrue(_same_host("https://example.com/a", "example.com"))
        self.assertFalse(_same_host("https://sub.example.com/a", "example.com"))

if __name__ == "__main__":
    unittest.main()
