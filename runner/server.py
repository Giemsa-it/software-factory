"""
Factory runner - a small HTTP server that n8n calls.

Right now it has one job: /refine runs the refinement prompt through Claude Code
(`claude -p`), so the AI step can use a Claude Pro subscription instead of an API key.
Later (Basic B) it gets /run and /status endpoints for starting the coding agent.

Start it:
    export FACTORY_TOKEN="pick-a-long-random-string"
    python3 runner/server.py

n8n must send the same token in the header X-Factory-Token.
"""

import json
import os
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8787"))
TOKEN = os.environ.get("FACTORY_TOKEN")
REFINE_TIMEOUT_SECONDS = 300


def claude_env():
    """Environment for claude: drop any API key so the Pro subscription is used."""
    env = dict(os.environ)
    env.pop("ANTHROPIC_API_KEY", None)
    return env


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"ok": True})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.headers.get("X-Factory-Token") != TOKEN:
            self._send(401, {"error": "bad or missing X-Factory-Token"})
            return
        if self.path != "/refine":
            self._send(404, {"error": "not found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length) or b"{}")
            prompt = data["prompt"]
        except (ValueError, KeyError):
            self._send(400, {"error": "body must be JSON with a 'prompt' field"})
            return

        # Run in an empty temp folder so the refinement step can't touch the repo.
        with tempfile.TemporaryDirectory() as tmp:
            try:
                result = subprocess.run(
                    ["claude", "-p", prompt],
                    cwd=tmp,
                    env=claude_env(),
                    capture_output=True,
                    text=True,
                    timeout=REFINE_TIMEOUT_SECONDS,
                )
            except subprocess.TimeoutExpired:
                self._send(504, {"error": "claude timed out"})
                return

        if result.returncode != 0:
            self._send(500, {"error": "claude failed", "stderr": result.stderr[-2000:]})
            return
        self._send(200, {"output": result.stdout.strip()})

    def log_message(self, fmt, *args):
        print("[runner]", fmt % args)


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("Set FACTORY_TOKEN first, e.g. export FACTORY_TOKEN=some-long-secret")
    print(f"[runner] listening on port {PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
