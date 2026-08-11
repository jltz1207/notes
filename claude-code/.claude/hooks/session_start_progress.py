#!/usr/bin/env python3
"""SessionStart hook: inject claude-code/progress.md into context, but only
when the session's cwd is inside the claude-code/ subfolder of this vault."""
import json
import os
import sys

# script lives at claude-code/.claude/hooks/, so 3 levels up is claude-code/ itself
CLAUDE_CODE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROGRESS_FILE = os.path.join(CLAUDE_CODE_DIR, "progress.md")


def main():
    payload = json.load(sys.stdin)
    cwd = payload.get("cwd", "")
    # belt-and-suspenders: settings.json already only loads when cwd resolves
    # under claude-code/, but guard here too in case walk-up scoping changes.
    if "claude-code" not in os.path.normpath(cwd).split(os.sep):
        return

    try:
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            content = f.read()
    except FileNotFoundError:
        return

    output = {
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": "## claude-code/progress.md\n\n" + content,
        }
    }
    print(json.dumps(output))


if __name__ == "__main__":
    main()
