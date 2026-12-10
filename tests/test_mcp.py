import unittest
class McpContractTests(unittest.TestCase):
    def test_entrypoint_exists(self):
        from pathlib import Path
        self.assertTrue((Path(__file__).resolve().parents[1]/"run_server.py").exists())
if __name__=="__main__":unittest.main()
