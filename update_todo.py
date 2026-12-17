#!/usr/bin/env python3
"""Update the README TODO list using the main-to-dev code changes.

The existing README TODO list is the baseline.  Only files changed between
origin/main and HEAD are re-scanned; entries in all other files are left
untouched.  For surviving TODOs, line numbers are adjusted by the actual
line movement in the changed file, which preserves the baseline's numbering
convention while applying the line updates introduced by the code changes.
"""
import re
import subprocess
from pathlib import Path

TITLE = "### 📝 Complete TODO List"
TODO_RE = re.compile(r"#\s*TODO\b\s*:?\s*(.*?)\s*$")
ENTRY_RE = re.compile(r"^- \[ \] \*\*(.+?):(\d+)\*\* - (.*)$")


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


def parse_todos(text):
    todos = []
    for lineno, line in enumerate(text.splitlines(), 1):
        match = TODO_RE.search(line)
        if match:
            todos.append({"line": lineno, "desc": match.group(1).strip()})
    return todos


def parse_readme(text):
    title_pos = text.index(TITLE)
    entry_match = re.search(r"^- \[ \] \*\*", text[title_pos:], re.M)
    if not entry_match:
        raise RuntimeError("No TODO entries found after the TODO title")
    list_start = title_pos + entry_match.start()
    list_end = text.index("\n## ", list_start)
    entries = []
    for line in text[list_start:list_end].splitlines():
        match = ENTRY_RE.match(line)
        if match:
            entries.append({
                "path": match.group(1),
                "line": int(match.group(2)),
                "desc": match.group(3),
            })
    return list_start, list_end, entries


def show_file(path, revision):
    try:
        return git("show", f"{revision}:{path}")
    except subprocess.CalledProcessError:
        return None


def occurrence_index(todos, idx):
    desc = todos[idx]["desc"]
    return sum(1 for t in todos[:idx] if t["desc"] == desc)


def update_changed_file(path, baseline_entries):
    """Return updated entries for one changed Python file."""
    main_text = show_file(path, "origin/main")
    dev_text = show_file(path, "HEAD")
    main_todos = parse_todos(main_text) if main_text is not None else []
    dev_todos = parse_todos(dev_text) if dev_text is not None else []

    # Align baseline entries with the main-branch TODOs.  Description is
    # preferred; line proximity is a fallback for formatting differences.
    used_main = set()
    pairs = []
    for entry in baseline_entries:
        candidates = [
            j for j, todo in enumerate(main_todos)
            if j not in used_main and todo["desc"] == entry["desc"]
        ]
        if not candidates:
            candidates = [j for j in range(len(main_todos)) if j not in used_main]
        if candidates:
            j = min(candidates, key=lambda x: abs(main_todos[x]["line"] - entry["line"]))
            used_main.add(j)
            pairs.append((entry, main_todos[j], j))
        else:
            pairs.append((entry, None, None))

    dev_by_desc = {}
    for j, todo in enumerate(dev_todos):
        dev_by_desc.setdefault(todo["desc"], []).append(j)

    used_dev = set()
    updated = []
    removed = 0
    for entry, main_todo, main_idx in pairs:
        if main_todo is None:
            # No reliable main-branch counterpart; keep the baseline entry.
            updated.append(dict(entry))
            continue

        occ = occurrence_index(main_todos, main_idx)
        candidates = [
            j for j in dev_by_desc.get(main_todo["desc"], [])
            if j not in used_dev
        ]
        if not candidates:
            removed += 1
            continue

        # Prefer the same occurrence among identical TODO descriptions.
        if len(candidates) > occ:
            dev_idx = candidates[occ]
        else:
            dev_idx = candidates[0]
        used_dev.add(dev_idx)
        dev_todo = dev_todos[dev_idx]
        delta = dev_todo["line"] - main_todo["line"]
        new_entry = dict(entry)
        new_entry["line"] = entry["line"] + delta
        updated.append(new_entry)

    # Any TODO added in dev but absent from main is a new entry.
    added = 0
    for j, todo in enumerate(dev_todos):
        if j in used_dev:
            continue
        updated.append({
            "path": path,
            "line": todo["line"],
            "desc": todo["desc"],
        })
        added += 1

    print(f"  {path}: baseline={len(baseline_entries)} main={len(main_todos)} "
          f"dev={len(dev_todos)} removed={removed} updated={len(updated) - added} "
          f"added={added}")
    return updated


def main():
    try:
        git("fetch", "origin", "main:refs/remotes/origin/main")
    except subprocess.CalledProcessError:
        pass

    changed = git(
        "diff", "--name-only", "origin/main...HEAD", "--", "*.py",
        ":(exclude)update_todo.py",
    ).splitlines()
    changed = [p for p in changed if p.endswith(".py")]
    print("Changed Python files:", changed)

    readme_path = Path("README.md")
    text = readme_path.read_text(encoding="utf-8")
    list_start, list_end, entries = parse_readme(text)
    print("Baseline TODO entries:", len(entries))

    by_path = {}
    for entry in entries:
        by_path.setdefault(entry["path"], []).append(entry)

    changed_set = set(changed)
    new_entries = [e for e in entries if e["path"] not in changed_set]
    for path in changed:
        new_entries.extend(update_changed_file(path, by_path.get(path, [])))

    new_entries.sort(key=lambda e: (e["path"], e["line"]))

    lines = [
        f"- [ ] **{e['path']}:{e['line']}** - {e['desc']}"
        for e in new_entries
    ]
    replacement = "\n".join(lines) + "\n"
    new_text = text[:list_start] + replacement + text[list_end:]
    readme_path.write_text(new_text, encoding="utf-8")

    print("Final TODO entries:", len(new_entries))
    for e in new_entries:
        if e["path"] in changed_set:
            print(f"  {e['path']}:{e['line']} - {e['desc']}")


if __name__ == "__main__":
    main()
