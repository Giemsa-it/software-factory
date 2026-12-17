"""
Factory runner - a small HTTP server that n8n calls.

Endpoints (all except /health need the header X-Factory-Token):

  GET  /health   -> {"ok": true}                     is the runner alive?
  POST /refine   {"prompt": "..."} -> {"output": ...} AI step: run the prompt through Claude
  POST /run      {"issue": 7}      -> 202 started     Basic B: build an issue in the background
  GET  /status   -> {"state": ..., "issue": ...}      what is the runner doing right now?
  POST /collect  -> {"new": true, ...the last build}  n8n collects a finished build's result
                                                     (each result is handed out only once)

/run answers immediately and builds in the background, so n8n doesn't have to wait.
Only ONE build runs at a time: if the runner is busy, /run answers 409.
A build that takes longer than 30 minutes is stopped. n8n's "Collect results"
workflow then reports it on the issue and marks it Stuck.

Start it from the repo root:
    export FACTORY_TOKEN="a-long-random-string"
    python3 runner/server.py
"""

import json
import os
import signal
import subprocess
import tempfile
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = int(os.environ.get("PORT", "8787"))
TOKEN = os.environ.get("FACTORY_TOKEN")

REPO_DIR = Path(__file__).resolve().parent.parent
BUILD_SCRIPT = REPO_DIR / "scripts" / "build-issue.sh"

REFINE_TIMEOUT_SECONDS = 5 * 60
BUILD_TIMEOUT_SECONDS = 30 * 60


# ----- The current (or last) build ------------------------------------------
# state is one of: "idle", "running", "finished", "timeout"
# collected: has n8n already picked up this result?
job = {"state": "idle", "issue": None, "started": None, "finished": None,
       "exit_code": None, "output": "", "collected": True}
job_lock = threading.Lock()


def now():
    return datetime.now().isoformat(timespec="seconds")


def claude_env():
    """Environment for claude: drop any API key so the Pro subscription is used."""
    env = dict(os.environ)
    env.pop("ANTHROPIC_API_KEY", None)
    return env


# ----- AI step ----------------------------------------------------------------

def refine(prompt):
    """Run the refinement prompt through Claude Code in an empty folder (it can't touch the repo)."""
    with tempfile.TemporaryDirectory() as empty_folder:
        result = subprocess.run(
            ["claude", "-p", prompt],
            cwd=empty_folder, env=claude_env(),
            capture_output=True, text=True, timeout=REFINE_TIMEOUT_SECONDS,
        )
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-2000:])
    return result.stdout.strip()


# ----- Basic B: building an issue ---------------------------------------------

def clean_up_after_timeout():
    """The agent ran too long: throw away the half-finished work, back to main.
    (n8n reports the timeout on the issue when it collects the result.)"""
    for cmd in (["git", "checkout", "--", "."], ["git", "clean", "-fd"], ["git", "checkout", "main"]):
        subprocess.run(cmd, cwd=REPO_DIR, capture_output=True, text=True)


def build_in_background(issue):
    """Run scripts/build-issue.sh for one issue. Runs in its own thread."""
    process = subprocess.Popen(
        ["bash", str(BUILD_SCRIPT), str(issue)],
        cwd=REPO_DIR, env=claude_env(),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        start_new_session=True,   # own process group, so we can stop claude too
    )
    try:
        output, _ = process.communicate(timeout=BUILD_TIMEOUT_SECONDS)
        state = "finished"
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGTERM)   # stop the script AND claude
        output, _ = process.communicate()
        state = "timeout"
        clean_up_after_timeout()

    with job_lock:
        job.update(state=state, finished=now(), exit_code=process.returncode,
                   output=output[-3000:])
    print(f"[runner] issue #{issue}: {state} (exit code {process.returncode})")


def start_build(issue):
    """Start a build if the runner is free. Returns False if it is busy."""
    with job_lock:
        if job["state"] == "running":
            return False
        job.update(state="running", issue=issue, started=now(), finished=None,
                   exit_code=None, output="", collected=False)
    threading.Thread(target=build_in_background, args=(issue,), daemon=True).start()
    print(f"[runner] started build of issue #{issue}")
    return True


def collect_result():
    """Hand out the last build's result - but only once, so n8n reports it once."""
    with job_lock:
        is_new = job["state"] in ("finished", "timeout") and not job["collected"]
        if is_new:
            job["collected"] = True
        return {"new": is_new, **job}


# ----- HTTP ---------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):

    def send_json(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def has_valid_token(self):
        if self.headers.get("X-Factory-Token") == TOKEN:
            return True
        self.send_json(401, {"error": "bad or missing X-Factory-Token"})
        return False

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        return json.loads(self.rfile.read(length) or b"{}")

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {"ok": True})
        elif self.path == "/status":
            if self.has_valid_token():
                with job_lock:
                    self.send_json(200, dict(job))
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if not self.has_valid_token():
            return
        try:
            data = self.read_json()
        except ValueError:
            self.send_json(400, {"error": "body must be JSON"})
            return

        if self.path == "/refine":
            if "prompt" not in data:
                self.send_json(400, {"error": "missing 'prompt'"})
                return
            try:
                self.send_json(200, {"output": refine(data["prompt"])})
            except subprocess.TimeoutExpired:
                self.send_json(504, {"error": "claude timed out"})
            except RuntimeError as error:
                self.send_json(500, {"error": "claude failed", "stderr": str(error)})

        elif self.path == "/collect":
            self.send_json(200, collect_result())

        elif self.path == "/run":
            issue = data.get("issue")
            if not isinstance(issue, int):
                self.send_json(400, {"error": "missing 'issue' (a number)"})
            elif start_build(issue):
                self.send_json(202, {"started": issue})
            else:
                self.send_json(409, {"error": "busy", "issue": job["issue"]})

        else:
            self.send_json(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        print("[runner]", fmt % args)


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("Set FACTORY_TOKEN first, e.g. export FACTORY_TOKEN=a-long-secret")
    print(f"[runner] listening on port {PORT}, repo: {REPO_DIR}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
