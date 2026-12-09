"""CLI for the isolated MacDots media worker prototype."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .manifest import validate_project
from .qa import check_video
from .render import render_project
from .voice import render_voice


def main() -> int:
    parser = argparse.ArgumentParser(prog="macdots-worker")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "voice", "render"):
        command = commands.add_parser(name)
        command.add_argument("project", type=Path)
    qa = commands.add_parser("qa")
    qa.add_argument("video", type=Path)
    args = parser.parse_args()

    if args.command == "validate":
        result = validate_project(args.project)
        result.pop("shots", None)
    elif args.command == "voice":
        result = render_voice(args.project)
    elif args.command == "render":
        result = render_project(args.project)
    else:
        result = check_video(args.video)

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
