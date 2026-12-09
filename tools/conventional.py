"""Conventional Commits helpers: validate messages and build release notes."""

from __future__ import annotations

import re
import subprocess
from collections import defaultdict
from dataclasses import dataclass

# https://www.conventionalcommits.org/en/v1.0.0/
TYPES = (
    "feat",
    "fix",
    "docs",
    "style",
    "refactor",
    "perf",
    "test",
    "build",
    "ci",
    "chore",
    "revert",
)

HEADER_RE = re.compile(
    r"^(?P<type>"
    + "|".join(TYPES)
    + r")"
    r"(?:\((?P<scope>[^)]+)\))?"
    r"(?P<breaking>!)?"
    r": "
    r"(?P<description>.+)$"
)

SECTION_TITLES = {
    "feat": "Features",
    "fix": "Bug Fixes",
    "perf": "Performance",
    "refactor": "Refactoring",
    "docs": "Documentation",
    "test": "Tests",
    "build": "Build",
    "ci": "CI",
    "chore": "Chores",
    "style": "Style",
    "revert": "Reverts",
}

SECTION_ORDER = (
    "feat",
    "fix",
    "perf",
    "refactor",
    "docs",
    "test",
    "build",
    "ci",
    "chore",
    "style",
    "revert",
)


@dataclass(frozen=True)
class ConventionalCommit:
    type: str
    scope: str | None
    description: str
    breaking: bool
    raw_header: str
    sha: str | None = None


def first_line(message: str) -> str:
    for line in message.splitlines():
        if line.strip():
            return line.strip()
    return ""


def validate_commit_message(message: str) -> str | None:
    """
    Return an error string if the message is not a conventional commit; else None.
    Merge/revert noise from GitHub is allowed when clearly identifiable.
    """
    header = first_line(message)
    if not header:
        return "empty commit message"

    # Allow merge commits and GitHub revert titles produced by the UI.
    if header.startswith("Merge ") or header.startswith("Revert "):
        return None

    match = HEADER_RE.match(header)
    if not match:
        types = ", ".join(TYPES)
        return (
            f"header must match Conventional Commits: "
            f"type(scope)!: description\n"
            f"  got: {header!r}\n"
            f"  types: {types}"
        )

    description = match.group("description").strip()
    if not description:
        return "description must not be empty"
    if description[0].isupper() and not description.startswith(("HTTP", "API", "SPL", "MCP")):
        # Soft preference only — do not fail on capitalization.
        pass
    if description.endswith("."):
        return "description must not end with a period"

    return None


def parse_commit(message: str, sha: str | None = None) -> ConventionalCommit | None:
    header = first_line(message)
    match = HEADER_RE.match(header)
    if not match:
        return None
    return ConventionalCommit(
        type=match.group("type"),
        scope=match.group("scope"),
        description=match.group("description").strip(),
        breaking=bool(match.group("breaking"))
        or "BREAKING CHANGE" in message
        or "BREAKING-CHANGE" in message,
        raw_header=header,
        sha=sha,
    )


def git_log_oneline_range(since_ref: str | None, until_ref: str = "HEAD") -> list[tuple[str, str]]:
    """Return list of (sha, subject) for commits after since_ref (exclusive)."""
    if since_ref:
        rev = f"{since_ref}..{until_ref}"
    else:
        rev = until_ref
    out = subprocess.check_output(
        ["git", "log", "--pretty=format:%H%x00%s", rev],
        text=True,
    ).strip()
    if not out:
        return []
    rows = []
    for line in out.splitlines():
        sha, _, subject = line.partition("\x00")
        if sha and subject:
            rows.append((sha, subject))
    return rows


def latest_version_tag() -> str | None:
    try:
        tag = subprocess.check_output(
            ["git", "describe", "--tags", "--abbrev=0", "--match", "v*"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return tag or None
    except subprocess.CalledProcessError:
        return None


def build_release_notes(
    commits: list[ConventionalCommit],
    *,
    package_id: str,
    version: str,
) -> str:
    """Markdown release notes grouped by conventional type."""
    lines = [
        f"Packaged `{package_id}` {version} from `drew_health/`.",
        "",
        "Install the `.tgz` in Splunk (Manage Apps → Install app from file), "
        "or extract under `$SPLUNK_HOME/etc/apps/`.",
        "",
    ]

    breaking = [c for c in commits if c.breaking]
    if breaking:
        lines.append("## Breaking Changes")
        lines.append("")
        for c in breaking:
            scope = f"**{c.scope}:** " if c.scope else ""
            lines.append(f"- {scope}{c.description}")
        lines.append("")

    by_type: dict[str, list[ConventionalCommit]] = defaultdict(list)
    for c in commits:
        by_type[c.type].append(c)

    any_section = False
    for type_name in SECTION_ORDER:
        items = by_type.get(type_name) or []
        if not items:
            continue
        any_section = True
        lines.append(f"## {SECTION_TITLES[type_name]}")
        lines.append("")
        for c in items:
            scope = f"**{c.scope}:** " if c.scope else ""
            suffix = f" ({c.sha[:7]})" if c.sha else ""
            lines.append(f"- {scope}{c.description}{suffix}")
        lines.append("")

    if not any_section and not breaking:
        lines.append("## Changes")
        lines.append("")
        lines.append("- No conventional commits found in this range.")
        lines.append("")

    lines.append("Splunkbase certification/publish is a separate step.")
    lines.append("")
    return "\n".join(lines)


def release_notes_since_last_tag(package_id: str, version: str) -> str:
    since = latest_version_tag()
    parsed: list[ConventionalCommit] = []
    for sha, subject in git_log_oneline_range(since):
        commit = parse_commit(subject, sha=sha)
        if commit:
            parsed.append(commit)
    return build_release_notes(parsed, package_id=package_id, version=version)
