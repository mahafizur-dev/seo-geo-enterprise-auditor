import unittest
from analyzers.geo_analyzer import analyze_geo_signals
class GeoTests(unittest.TestCase):
    def test_geo_is_structural_not_prediction(self):
        result=analyze_geo_signals({"question_headings":["What is X?"],"lists_count":2})
        self.assertEqual(len(result["question_headings"]),1)
        self.assertIn("do not measure",result["limitations"])
if __name__=="__main__":unittest.main()
