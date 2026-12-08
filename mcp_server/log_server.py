from pathlib import Path
from mcp.server.mcpserver import MCPServer
import os
import random
from datetime import datetime
import subprocess
import sys

mcp = MCPServer("anjee-oncall-logs")

ROOT = Path(__file__).resolve().parent.parent
CODE_DIR = ROOT / "shop_app"
LOG_FILE = ROOT / "logs" / "app.log"


def _read_log_lines() -> list[str]:
    return LOG_FILE.read_text().splitlines()


@mcp.tool()
def get_errors(limit: int = 5) -> str:
    """Return the most recent ERROR entries from the app log, each with its traceback. Use this first when investigating an alert."""
    errors = []
    temp = None
    for log in _read_log_lines():
        if "ERROR" in log:
            temp = [log]
            errors.append(temp)
        elif temp is not None and (log.startswith(" ") or "Error" in log):
            temp.append(log)
        else:
            temp = None
    if not errors:
        return "No errors found."
    errors = errors[-limit:]          # keep only the last `limit` errors
    return "\n\n".join("\n".join(block) for block in errors)


@mcp.tool()
def search_logs(text: str) -> str:
    """Return every log line that contains the given text (case-insensitive). Example: search_logs("req=nl33")"""
    output = [log for log in _read_log_lines() if text.lower() in log.lower()]
    return "\n".join(output) if output else f"No log lines contain '{text}'."


@mcp.tool()
def create_jira_ticket(summary: str, details: str) -> str:
    """Create a Jira ticket for a bug. summary = one-line title, details = error text or traceback. Returns the new ticket id."""
    api_key = os.environ.get("JIRA_API_KEY", "fake-key")   # real key would come from the environment
    if not api_key:
        return "Error: JIRA_API_KEY is not set."
    ticket_id = f"ONCALL-{random.randint(100, 999)}"
    # FAKE: a real version would call the Jira API here using api_key
    return f"JIRA ticket created: {ticket_id}"


@mcp.tool()
def post_slack_message(channel: str, message: str) -> str:
    """Post a message to a Slack channel, e.g. channel="#oncall". Returns a confirmation."""
    time_now = datetime.now().strftime("%I:%M %p")   # e.g. 01:45 PM
    # FAKE: a real version would call the Slack API here
    return f"Message in Slack {channel} at {time_now}: {message}"


@mcp.tool()
def read_code_file(path: str) -> str:
    """___ clear description, with an example path ___"""
    full = (ROOT / path).resolve()
    if CODE_DIR not in full.parents or not full.is_file():
        return f"Not allowed: {path}"
    lines = full.read_text().splitlines()
    numbered = []
    for n, line in enumerate(lines, start=1):
        numbered.append(f"{n}| {line}")

    return "\n".join(numbered)

@mcp.tool()
def run_tests() -> str:
    """Run the shop app's test suite (pytest) and return the result. Use this to check if the code works, before and after a fix."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "shop_app", "-q", "--tb=line"],
            capture_output=True,   # keep the output, don't print it
            text=True,             # output as a string, not bytes
            cwd=ROOT,              # run from the project folder
            timeout=60,            # stop if tests take longer than 60 seconds
        )
    except subprocess.TimeoutExpired:
        return "FAILED: tests took longer than 60 seconds and were stopped."

    status = "ALL TESTS PASSED" if result.returncode == 0 else "SOME TESTS FAILED"
    output = (result.stdout + result.stderr).splitlines()
    last_lines = "\n".join(output[-40:])   # only the last 40 lines, so the AI isn't flooded
    return f"{status}\n\n{last_lines}"

if __name__ == "__main__":
    mcp.run()