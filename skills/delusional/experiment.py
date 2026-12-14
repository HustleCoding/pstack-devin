"""Test edits on fresh Git snapshots. No model output supplies a command."""

import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf-8")


def sources(case):
    return {name: git("show", f"{case['head']}:{name}") for name in case["files"]}


def new_case(task, files, check):
    if not task.strip() or not check or not check[0]:
        raise ValueError("A nonempty task and --check command are required")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Commit the tracked changes first. The experiment uses HEAD.")
    for name in files:
        path = Path(name)
        if (not name or path.is_absolute() or ".." in path.parts or str(path) != name
                or not path.is_file() or path.resolve() != Path.cwd() / path):
            raise ValueError(f"Expected an existing regular file relative to the Git root: {name!r}")
    if len(files) != len(set(files)):
        raise ValueError("List each editable file once")
    case = {"head": git("rev-parse", "HEAD").strip(), "files": sorted(files),
            "task": task, "check": check}
    for name, text in sources(case).items():
        if "\0" in text or Path(name).read_bytes() != text.encode():
            raise ValueError(f"Expected UTF-8 text identical to HEAD: {name}")
    return case


def changed_files(original, edits):
    if not isinstance(edits, list) or not edits:
        raise ValueError("Expected at least one replacement")
    result = dict(original)
    for edit in edits:
        if not isinstance(edit, dict) or set(edit) != {"path", "old", "new"}:
            raise ValueError("Each edit needs exactly path, old and new")
        name, old, new = edit["path"], edit["old"], edit["new"]
        if not all(isinstance(s, str) and "\0" not in s for s in (name, old, new)):
            raise ValueError("Replacement fields must be text")
        if name not in original or not old or result[name].count(old) != 1:
            raise ValueError(f"Expected one exact match in an editable file: {name!r}")
        result[name] = result[name].replace(old, new, 1)
    if result == original:
        raise ValueError("Empty change")
    return result


def snapshot(head, target):
    with tempfile.TemporaryFile() as archive:
        subprocess.run(["git", "archive", "--format=tar", head], stdout=archive, check=True)
        archive.seek(0)
        with tarfile.open(fileobj=archive) as tree:
            tree.extractall(target, filter="data")


def experiment(case, edits=None):
    """Return (passed, patch). A broken test runner is not a failed assertion."""
    original = sources(case)
    result = changed_files(original, edits) if edits is not None else original
    with tempfile.TemporaryDirectory(prefix="pstack-") as folder:
        root = Path(folder).resolve()
        work = root / "source"
        snapshot(case["head"], work)
        for name, text in result.items():
            path = work / name
            if (path.resolve() != path or not path.is_file()
                    or path.read_bytes() != original[name].encode()):
                raise ValueError(f"Archive does not match the requested source: {name}")
            if text == original[name]:
                continue
            for prefix, contents in (("a", original[name]), ("b", text)):
                copy = root / prefix / name
                copy.parent.mkdir(parents=True, exist_ok=True)
                copy.write_bytes(contents.encode())
                copy.chmod(path.stat().st_mode & 0o777)
            path.write_bytes(text.encode())
        patch = ""
        if edits is not None:
            diff = subprocess.run(
                ["git", "diff", "--no-index", "--no-prefix", "--no-ext-diff", "--", "a", "b"],
                cwd=root, stdout=subprocess.PIPE, check=False,
            )
            if diff.returncode != 1 or not diff.stdout:
                raise ValueError(f"Cannot generate the patch: git diff exited {diff.returncode}")
            patch = diff.stdout.decode("utf-8")
        check = subprocess.run(case["check"], cwd=work, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, check=False)
        if check.returncode not in (0, 1):
            raise ValueError(f"Check exited {check.returncode}: {check.stdout.decode(errors='replace')}")
        return {"passed": check.returncode == 0, "patch": patch,
                "output": check.stdout.decode(errors="replace")}
