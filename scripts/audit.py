#!/usr/bin/env python3

from argparse import ArgumentParser
from pathlib import Path
import re
import subprocess
import sys


REPO_ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN = {
    ".cursor/": "Cursor filesystem path",
    "Task tool": "Cursor Task tool",
    "`Task`": "Cursor Task call",
    "pstack-models.mdc": "Cursor model rule",
    "`/loop": "Cursor loop command",
    "/deslop": "Cursor-only cleanup skill",
    "cursor.com/docs": "Cursor runtime documentation",
    "subagent_type": "Cursor subagent type",
    "run_in_background": "Cursor Task option",
    "agent-transcripts": "Cursor transcript layout",
    "Cursor's `/loop`": "Cursor loop command",
    '@cursor-skill/': "Cursor package namespace",
    'environment: "cloud"': "Cursor cloud environment",
    "cursor-team-kit": "Cursor-only plugin dependency",
    "Task schema": "Cursor Task schema",
    "Cursor dashboard": "Cursor dashboard runtime",
    "Codex": "Codex leftover",
    ".codex/": "Codex filesystem path",
    "collaboration agent": "Codex collaboration agent",
    "reasoning_effort": "Codex spawn option",
    "subagent_explore": "unpinned subagent model",
    "subagent_general": "unpinned parent inheritance",
    "spawn_agent": "Codex spawn tool",
    "wait_agent": "Codex wait tool",
    "fork_turns": "Codex spawn option",
}
AUDITED_SUFFIXES = {".md", ".ts", ".js", ".mjs", ".json", ".sh"}
FOREIGN_MODELS = re.compile(r"\b(?:claude-[a-z0-9.-]+|grok-[a-z0-9.-]+|fable-[a-z0-9.-]+|gpt-[a-z0-9.-]+)\b", re.I)
ASTRA_PROFILES = {
    f"pstack-astra-{effort}{suffix}": f"gpt-6-3-astra-{effort}"
    for effort in ("low", "medium", "high", "xhigh", "max")
    for suffix in ("", "-readonly")
}
READ_ONLY_TOOLS = {"read", "grep", "glob", "web_search", "webfetch"}
READ_ONLY_ROLES = {
    "how explorers", "how explainer", "why investigators", "why synthesizer",
    "interrogate reviewers", "arena cross-judge pool", "reflect tooling",
    "reflect judgment", "reflect divergent", "reflect synthesizer",
}
PROFILE_FIELDS = {"name", "description", "model", "allowed-tools", "max-nesting", "tools"}
MODEL_ROUTE_REFERENCE = re.compile(r"model route `([^`]+)`")
PANEL_ROUTE_COUNT_SETTINGS = {
    "arena runners": "default arena candidates",
    "architect runners": "default arena candidates",
    "interrogate reviewers": "default review panel",
}


def parse_args():
    parser = ArgumentParser()
    parser.add_argument("--skills-root", type=Path, default=REPO_ROOT / "skills")
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "config.example.md")
    parser.add_argument("--live-models", action="store_true", help="verify profile models against `devin models`")
    return parser.parse_args()


def frontmatter(text: str) -> tuple[dict[str, object], str]:
    if not text.startswith("---\n"):
        raise ValueError("missing opening frontmatter delimiter")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise ValueError("missing closing frontmatter delimiter")
    fields: dict[str, object] = {}
    last_key: str | None = None
    for line in text[4:end].splitlines():
        stripped = line.strip()
        if stripped.startswith("- ") and last_key is not None:
            existing = fields.setdefault(last_key, [])
            if not isinstance(existing, list):
                raise ValueError(f"mixed scalar and list value for field: {last_key}")
            existing.append(stripped[2:].strip())
            continue
        if ":" not in line:
            raise ValueError(f"invalid frontmatter line: {line}")
        key, value = line.split(":", 1)
        if key.strip() in fields:
            raise ValueError(f"duplicate frontmatter field: {key.strip()}")
        last_key = key.strip()
        fields[last_key] = value.strip() if value.strip() else []
    return fields, text[end + 5 :]


def agent_profiles(agents_dir: Path, *, installed: bool = False) -> tuple[set[str], list[str]]:
    errors: list[str] = []
    profiles: set[str] = set()
    if not agents_dir.is_dir():
        return profiles, [f"{agents_dir}: missing agents directory"]
    for path in sorted(agents_dir.glob("*.md")):
        if installed and path.stem not in ASTRA_PROFILES:
            continue
        text = path.read_text()
        try:
            fields, _ = frontmatter(text)
        except ValueError as exc:
            errors.append(f"{path}: {exc}")
            continue
        unknown = set(fields) - PROFILE_FIELDS
        if unknown:
            errors.append(f"{path}: unknown frontmatter fields {sorted(unknown)}")
        if fields.get("name", path.stem) != path.stem:
            errors.append(f"{path}: frontmatter name {fields.get('name')!r} != file name {path.stem!r}")
        if not fields.get("description"):
            errors.append(f"{path}: empty description")
        model = fields.get("model")
        expected = ASTRA_PROFILES.get(path.stem)
        if not expected:
            errors.append(f"{path}: unapproved model: {model}")
        elif model != expected:
            errors.append(f"{path}: expected {expected}, found {model}")
        if path.stem.endswith("-readonly"):
            tools = fields.get("allowed-tools")
            if not isinstance(tools, list) or set(tools) != READ_ONLY_TOOLS or "tools" in fields:
                errors.append(f"{path}: invalid read-only tool list")
        elif "allowed-tools" in fields or "tools" in fields:
            errors.append(f"{path}: unexpected tool restrictions on a writer")
        profiles.add(path.stem)
    return profiles, errors


def parse_model_slugs(output: str) -> set[str]:
    slugs: set[str] = set()
    for line in output.splitlines():
        if not line.startswith("  ") or line.startswith("   "):
            continue
        token = line.strip().split()[0] if line.strip() else ""
        if token and not token.endswith(":") and re.fullmatch(r"[a-z0-9][a-z0-9.-]*", token):
            slugs.add(token)
    return slugs


def live_models() -> tuple[set[str], str | None]:
    try:
        result = subprocess.run(["devin", "models"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return set(), f"could not run `devin models`: {exc}"
    if result.returncode != 0:
        return set(), f"`devin models` failed: {result.stderr.strip()}"
    return parse_model_slugs(result.stdout), None


def model_routes(config_path: Path, profiles: set[str]) -> tuple[dict[str, list[str]], list[str]]:
    errors: list[str] = []
    routes: dict[str, list[str]] = {}
    if not config_path.is_file():
        return routes, [f"{config_path}: missing config"]

    text = config_path.read_text()
    marker = "## Model routes\n"
    start = text.find(marker)
    if start < 0:
        return routes, [f"{config_path}: missing '## Model routes' section"]
    section_start = start + len(marker)
    section_end = text.find("\n## ", section_start)
    section = text[section_start : section_end if section_end >= 0 else len(text)]

    for line in section.splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"- ([a-z][a-z0-9 -]*): (.+)", line)
        if not match:
            errors.append(f"{config_path}: invalid model-route line: {line}")
            continue
        role, raw_values = match.groups()
        if role in routes:
            errors.append(f"{config_path}: duplicate model route: {role}")
            continue
        values = [v.strip() for v in raw_values.split(",")]
        for value in values:
            if value not in profiles or value not in ASTRA_PROFILES:
                errors.append(f"{config_path}: unknown profile for {role}: {value}")
            elif value.endswith("-readonly") != (role in READ_ONLY_ROLES):
                errors.append(f"{config_path}: wrong tool access for {role}: {value}")
        routes[role] = values

    for role, count_setting in PANEL_ROUTE_COUNT_SETTINGS.items():
        count_match = re.search(rf"(?m)^- {re.escape(count_setting)}: ([0-9]+)$", text)
        if not count_match:
            errors.append(f"{config_path}: missing panel count setting: {count_setting}")
            continue
        expected_count = int(count_match.group(1))
        actual_count = len(routes.get(role, []))
        if actual_count != expected_count:
            errors.append(f"{config_path}: {role} needs {expected_count} entries, found {actual_count}")
    if not routes.get("arena cross-judge pool"):
        errors.append(f"{config_path}: empty arena cross-judge pool")
    return routes, errors


def main() -> int:
    args = parse_args()
    errors: list[str] = []
    route_references: set[str] = set()
    names = [line.strip() for line in (REPO_ROOT / "manifest.txt").read_text().splitlines() if line.strip()]

    if len(names) != len(set(names)):
        errors.append("manifest.txt: duplicate skill names")
    actual_names = {p.name for p in args.skills_root.iterdir() if (p / "SKILL.md").is_file()}
    if args.skills_root.resolve() == (REPO_ROOT / "skills").resolve():
        for name in sorted(actual_names - set(names)):
            errors.append(f"manifest.txt: unlisted skill: {name}")

    for name in names:
        folder = args.skills_root / name
        skill_file = folder / "SKILL.md"
        if not skill_file.is_file():
            errors.append(f"{name}: missing SKILL.md")
            continue

        text = skill_file.read_text()
        try:
            fields, _ = frontmatter(text)
        except ValueError as exc:
            errors.append(f"{name}: {exc}")
            continue

        if set(fields) != {"name", "description"}:
            errors.append(f"{name}: frontmatter fields are {sorted(fields)}")
        if fields.get("name") != name:
            errors.append(f"{name}: frontmatter name is {fields.get('name')!r}")
        if not fields.get("description"):
            errors.append(f"{name}: empty description")

        for path in folder.rglob("*"):
            if {"node_modules", "__pycache__"} & set(path.relative_to(folder).parts):
                continue
            if not path.is_file() or path.suffix not in AUDITED_SUFFIXES:
                continue
            contents = path.read_text()
            route_references.update(MODEL_ROUTE_REFERENCE.findall(contents))
            for token, reason in FORBIDDEN.items():
                if token in contents:
                    errors.append(f"{path}: {reason}: {token}")

            if re.search(r"(?m)^(<<<<<<<|=======|>>>>>>>)", contents):
                errors.append(f"{path}: unresolved merge conflict")
            for model in FOREIGN_MODELS.findall(contents):
                errors.append(f"{path}: pinned model slug: {model}")
            for target in re.findall(r"\]\(([^)]+)\)", contents) if path.suffix == ".md" else []:
                if "://" in target or target.startswith("#"):
                    continue
                relative_target = target.split("#", 1)[0]
                if (relative_target.startswith(("./", "../")) or relative_target.endswith((".md", ".sh", ".mjs", ".ts"))) and not (path.parent / relative_target).exists():
                    errors.append(f"{path}: missing Markdown target {target}")

            for match in re.finditer(r"(?:references|playbooks)/[A-Za-z0-9_.\-/]+", contents):
                relative = match.group(0).rstrip(".,:;)")
                if not (folder / relative).exists():
                    errors.append(f"{path}: missing referenced path {relative}")

    setup_text = (args.skills_root / "setup-pstack" / "SKILL.md").read_text() if (args.skills_root / "setup-pstack" / "SKILL.md").is_file() else ""
    example = re.search(r"```md\n(.*?)\n```", setup_text, re.S)
    if example and example.group(1).strip() != (REPO_ROOT / "config.example.md").read_text().strip():
        errors.append("setup-pstack: configuration example differs from config.example.md")

    agents_dir = args.skills_root.parent / "agents"
    profiles, profile_errors = agent_profiles(agents_dir, installed=agents_dir.resolve() != REPO_ROOT / "agents")
    errors.extend(profile_errors)
    for missing in sorted(ASTRA_PROFILES.keys() - profiles):
        errors.append(f"{agents_dir}: missing profile {missing}")
    if args.live_models:
        available, live_error = live_models()
        if live_error:
            errors.append(live_error)
        else:
            for model in sorted(set(ASTRA_PROFILES.values()) - available):
                errors.append(f"model not listed by `devin models`: {model}")
    routes, route_errors = model_routes(args.config, profiles)
    errors.extend(route_errors)
    route_names = set(routes)
    for role in sorted(route_references - route_names):
        errors.append(f"{args.config}: missing model route referenced by a skill: {role}")
    for role in sorted(route_names - route_references):
        errors.append(f"{args.config}: unused model route: {role}")

    if errors:
        print("pstack audit failed")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"pstack audit passed: {len(names)} skills")
    return 0


if __name__ == "__main__":
    sys.exit(main())
