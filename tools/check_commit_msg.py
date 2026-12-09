#!/usr/bin/env python3
"""Validate a commit message file (git commit-msg hook) or argv text."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tools.conventional import validate_commit_message


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "message_file",
        nargs="?",
        help="path to commit message file (as passed by git commit-msg hook)",
    )
    parser.add_argument(
        "--message",
        "-m",
        help="validate this message text instead of a file",
    )
    args = parser.parse_args(argv)

    if args.message is not None:
        message = args.message
    elif args.message_file:
        message = Path(args.message_file).read_text(encoding="utf-8")
    else:
        parser.error("provide message_file or --message")

    # Strip comment lines git may leave in the message file.
    cleaned = "\n".join(
        line for line in message.splitlines() if not line.startswith("#")
    )
    error = validate_commit_message(cleaned)
    if error:
        print("Commit message rejected (Conventional Commits).", file=sys.stderr)
        print(error, file=sys.stderr)
        print(
            "\nExample: feat(search): add drew_hc_search_kpis saved search",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
