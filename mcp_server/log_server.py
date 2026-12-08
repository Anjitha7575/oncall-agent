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

# ---------- Fixing tools (they change code, so they have safety rules) ----------

def _git(*args: str) -> str:
    """Run a git command in the project folder and return its output."""
    result = subprocess.run(["git", *args], capture_output=True, text=True, cwd=ROOT)
    return (result.stdout + result.stderr).strip()


def _current_branch() -> str:
    return _git("branch", "--show-current")


@mcp.tool()
def create_fix_branch(name: str) -> str:
    """Create a new git branch for a fix, e.g. name="coupon-crash". Always do this before changing any code."""
    branch = f"fix/{name}"
    _git("checkout", "-b", branch)
    return f"Now on branch: {_current_branch()}"


@mcp.tool()
def write_code_file(path: str, new_content: str) -> str:
    """Replace the full content of an existing shop app file, e.g. path="shop_app/app.py". Only works on a fix branch. Test files cannot be changed."""
    full = (ROOT / path).resolve()

    # Rule 1: only existing files inside shop_app/
    if CODE_DIR not in full.parents or not full.is_file():
        return f"Not allowed: {path}"
    # Rule 2: never change the tests (the agent must fix the code, not the exam!)
    if full.name.startswith("test_"):
        return "Not allowed: test files cannot be changed."
    # Rule 3: never change code on main
    if _current_branch() == "main":
        return "Not allowed: you are on main. Call create_fix_branch first."

    full.write_text(new_content)
    return f"Saved {path}. Now call run_tests to check the fix."


@mcp.tool()
def show_changes() -> str:
    """Show what changed in the code on this branch (git diff)."""
    diff = _git("diff")
    return diff if diff else "No changes yet."


@mcp.tool()
def submit_fix_for_review(title: str, summary: str) -> str:
    """Commit the fix, push the branch and open a GitHub pull request against main. Only works if all tests pass. Returns the PR link."""
    branch = _current_branch()
    if branch == "main":
        return "Not allowed: you are on main."

    # Gate: tests must pass first
    test_result = run_tests()
    if not test_result.startswith("ALL TESTS PASSED"):
        return "Blocked: tests are failing. Fix the code and run_tests again."

    # 1. Commit and push the branch
    _git("add", "shop_app")
    _git("commit", "-m", title)
    _git("push", "-u", "origin", branch)

    # 2. Open the PR with the GitHub CLI
    body = f"{summary}\n\n---\nTests:\n```\n{test_result}\n```\n_Opened by the on-call agent. A human must review and merge._"
    pr = subprocess.run(
        ["gh", "pr", "create", "--base", "main", "--head", branch, "--title", title, "--body", body],
        capture_output=True, text=True, cwd=ROOT,
    )
    if pr.returncode != 0:
        return f"Committed and pushed, but the PR failed: {pr.stderr.strip()}"

    return f"Pull request opened: {pr.stdout.strip()}\nA human must review and merge it. The agent never merges."
    
if __name__ == "__main__":
    mcp.run()