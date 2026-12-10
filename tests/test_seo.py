import unittest
from bs4 import BeautifulSoup
from crawler.html_parser import analyze_headings, extract_schema_data, count_robots_directives
class SeoTests(unittest.TestCase):
    def test_heading_question_and_hierarchy(self):
        soup=BeautifulSoup("<h1>Page</h1><h3>How does it work?</h3>","html.parser")
        headings,questions,issues=analyze_headings(soup)
        self.assertEqual(len(headings),2); self.assertEqual(questions,["How does it work?"]); self.assertEqual(len(issues),1)
    def test_jsonld_types(self):
        soup=BeautifulSoup('<script type="application/ld+json">{"@type":"Organization","name":"Example"}</script>',"html.parser")
        types,entities,invalid=extract_schema_data(soup)
        self.assertEqual(types,["Organization"]); self.assertIn("Example",entities); self.assertEqual(invalid,0)
    def test_none_alias(self): self.assertTrue(count_robots_directives("none")["noindex"])
if __name__=="__main__":unittest.main()
