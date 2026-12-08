# On-call Agent

An AI on-call agent that goes from **production error → fix → pull request**, with a human always making the final call.

It reads the app's logs, finds the broken line of code, fixes it on a new branch, runs the tests, and opens a PR with the test results. All the tools live in my own **MCP server**, and the safety rules are built into the tools, not just the prompt.

🔗 **Example PR opened by the agent:** [Fix 500 on /cart/total for unknown coupon codes (ONCALL-315)](https://github.com/Anjitha7575/oncall-agent/pull/1)

---

## How it works

```mermaid
flowchart LR
    U[👩‍💻 Prompt:<br/>find and fix the errors] --> AI[🧠 AI agent<br/>Claude]
    AI <--> MCP[🔧 MCP server<br/>log_server.py]
    MCP --> LOGS[📄 app.log]
    MCP --> CODE[🏪 shop_app code]
    MCP --> TESTS[🧪 pytest]
    MCP --> GIT[🌿 git branch + GitHub PR]
    MCP --> JS[🎫 Jira / 💬 Slack<br/>mocked]
    GIT --> H[👀 Human reviews and merges]
```

1. **Find:** the agent reads the error logs and sees `KeyError: 'FAKE50'` on line 23
2. **Understand:** it opens `shop_app/app.py` and finds the bad line
3. **Fix:** it makes a new branch and writes the fix
4. **Prove:** it runs the tests, and if they fail, it tries again
5. **Hand over:** it opens a PR with the test results, and a human reviews and merges it

The AI decides which tool to call and writes the fix. The tools only do the work, and they enforce the rules.

---

## The tools

| Tool | What it does |
|---|---|
| `get_errors` | Returns recent ERROR entries from the log, with tracebacks |
| `search_logs` | Finds log lines that contain some text |
| `read_code_file` | Shows a code file with line numbers |
| `run_tests` | Runs pytest and returns pass/fail |
| `create_fix_branch` | Creates a `fix/...` branch |
| `write_code_file` | Saves the AI's fixed code |
| `show_changes` | Shows the git diff |
| `submit_fix_for_review` | Commits, pushes and opens a GitHub PR |
| `create_jira_ticket` | Creates a ticket (mocked) |
| `post_slack_message` | Posts to a channel (mocked) |

---

## Safety rules (enforced in code)

A prompt only *asks* the AI to behave. These checks *force* it.

| The agent tries to… | Result |
|---|---|
| Read or write files outside `shop_app/` (e.g. `../.env`) | 🚫 Not allowed |
| Change code on `main` | 🚫 Must create a fix branch first |
| Edit test files | 🚫 Tests are the source of truth |
| Open a PR while tests fail | 🚫 Blocked |
| Merge the PR | 🚫 No tool for it, so only a human can merge |

Other guards: test runs time out after 60 seconds, and long outputs are cut so the AI isn't flooded.

---

## What the agent found

The log had two crashes on `/cart/total`:

- `FAKE50`: an unknown coupon crashed the app with a 500 error
- `save10`: a lowercase code also crashed, because coupons are case-sensitive

**Fix:** use `COUPONS.get(coupon)` and return a clean **400 "Invalid coupon"** instead of crashing. All 4 tests pass.

The agent also spotted a **test gap** (no test for lowercase codes) and a **stale log** (log line numbers didn't match the current code).

---

## Project structure

```
logs/app.log              production-style logs with the crashes
shop_app/app.py           small FastAPI shop app (has the bug)
shop_app/test_app.py      tests: the "contract" the fix must pass
mcp_server/log_server.py  the MCP server with all the tools
mcp_server/try_client.py  a small client for testing the tools by hand
```

---

## Run it yourself

Needs **Python 3.10+** and the GitHub CLI (`gh auth login`).

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install mcp fastapi httpx pytest

python -m pytest shop_app -q          # see the failing test
python mcp_server/try_client.py       # call the tools by hand
```

**Plug it into Claude Desktop:** Settings → Desktop app → Extensions → Edit config

```json
{
  "mcpServers": {
    "anjee-oncall": {
      "command": "/full/path/to/.venv/bin/python",
      "args": ["/full/path/to/mcp_server/log_server.py"]
    }
  }
}
```

Restart Claude and ask: *"Find the coupon bug, fix it on a new branch, make sure tests pass, and open a PR."*

---

## What I learned

- **MCP** is a standard plug: write tools once, and any AI agent can use them
- **Tool descriptions matter:** the AI reads them to decide what to call and in what order
- **Put safety in code, not in prompts:** branch-only edits, protected tests, a test gate, and humans merge
- **Keep tools small and simple:** each does one job, and the AI chains them

## Next steps

- [ ] GitHub Action that runs the tests on every PR
- [ ] Evals: 5+ different bugs, measuring fix rate, steps and cost
- [ ] My own agent loop with the Grok API, without Claude Desktop
- [ ] Tracing for every tool call (Langfuse)