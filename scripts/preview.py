"""Preview launcher accepts the preview daemon's Vite-compatible CLI arguments."""

import argparse
import os
import sys
from pathlib import Path

import uvicorn

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root / "build")]
parser = argparse.ArgumentParser()
parser.add_argument("--host", default="127.0.0.1")
parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "8000")))
parser.add_argument("--strictPort", action="store_true")
args = parser.parse_args()
uvicorn.run(
    "services.gateway.app:app", host=args.host, port=args.port, access_log=False, ws_max_size=1024
)
