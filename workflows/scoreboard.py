#!/usr/bin/env python3
"""Build the Thursday scoreboard page from projects/_weeks/scoreboard.json.

Each Thursday: append one week to scoreboard.json, run this, publish scoreboard.html
as the same artifact (same file path -> same URL).
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "projects" / "_weeks" / "scoreboard.json"
TEMPLATE = ROOT / "workflows" / "scoreboard-template.html"
OUT = ROOT / "projects" / "_weeks" / "scoreboard.html"


def main() -> int:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    if not data.get("weeks"):
        print("scoreboard.json has no weeks", file=sys.stderr)
        return 1
    html = TEMPLATE.read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    OUT.write_text(html.replace("/*DATA*/", payload), encoding="utf-8")
    print(f"wrote {OUT} ({len(data['weeks'])} week(s), latest {data['weeks'][-1]['id']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
