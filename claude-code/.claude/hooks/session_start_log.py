#!/usr/bin/env python3
"""SessionStart hook: append a one-line record (timestamp, session_id, source)
to .claude/logs/sessions.log. Pure side effect - no context is injected."""
import datetime
import json
import os
import sys

# script lives at claude-code/.claude/hooks/, so 3 levels up is claude-code/ itself
CLAUDE_CODE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG_DIR = os.path.join(CLAUDE_CODE_DIR, ".claude", "logs")
LOG_FILE = os.path.join(LOG_DIR, "sessions.log")


def main():
    payload = json.load(sys.stdin)
    cwd = payload.get("cwd", "")
    # belt-and-suspenders: settings.json already only loads when cwd resolves
    # under claude-code/, but guard here too in case walk-up scoping changes.
    if "claude-code" not in os.path.normpath(cwd).split(os.sep):
        return

    session_id = payload.get("session_id", "unknown")
    source = payload.get("source", "unknown")

    os.makedirs(LOG_DIR, exist_ok=True)
    timestamp = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"{timestamp} session_id={session_id} source={source} cwd={cwd}\n")


if __name__ == "__main__":
    main()
