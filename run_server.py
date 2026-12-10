from pathlib import Path
import sys
ROOT=str(Path(__file__).resolve().parent)
if ROOT not in sys.path: sys.path.insert(0,ROOT)
from mcp_server.server import run

if __name__ == "__main__":
    run()
