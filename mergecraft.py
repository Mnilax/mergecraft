"""Mergecraft - Local tools for open-source contributions. Python 3.10+."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import comparison
import dashboard
import scout

ROOT = Path(__file__).resolve().parent
FILES = ("SKILL.md", "scout.md", "prove.md", "review.md", "prompts.md")
TARGETS = {"codex": ".agents/skills", "antigravity": ".agents/skills",
           "claude": ".claude/skills", "portable": ".mergecraft"}
FIELDS = ("issue", "scope", "before", "after", "controls", "limitations",
          "duplicates", "rules", "privacy")


def install(folder, agent, apply):
    root = Path(folder).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Choose an existing project directory")
    dest = root / TARGETS[agent] / "mergecraft"
    for parent in (dest, *dest.parents):
        if parent == root:
            break
        if parent.is_symlink() or parent.resolve() != parent:
            raise ValueError("Refusing a redirected destination")
    files = {f: (ROOT / "skill" / "mergecraft" / f).read_bytes() for f in FILES}
    if dest.exists():
        if all((dest / f).is_file() and not (dest / f).is_symlink()
               and (dest / f).read_bytes() == data for f, data in files.items()):
            print("Already installed")
            return
        raise ValueError("Existing installation differs. Review it manually.")
    print(("Installing" if apply else "Preview only") + " -> " + str(dest))
    if apply:
        dest.mkdir(parents=True, exist_ok=False)
        for name, data in files.items():
            with (dest / name).open("xb") as file:
                file.write(data)
        print("Read " + str(dest / "SKILL.md"))


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def revision(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")


def snapshot(base):
    upstream = revision(base)
    head = revision("HEAD")
    fork = git("merge-base", upstream, head)
    if fork == head:
        raise ValueError("No branch commits to review")
    if git("status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("Working tree is not clean. Keep notes outside the checkout.")
    git("diff", "--check", fork, head)
    paths = git("diff", "--name-only", fork, head)
    if not paths:
        raise ValueError("Empty patch")
    return {"base": upstream, "head": head, "paths": paths.splitlines()}


def check(base, notes):
    live = snapshot(base)
    if not notes:
        print(json.dumps({**live, **dict.fromkeys(FIELDS, "")}, indent=2))
        return
    record = json.loads(Path(notes).read_text(encoding="utf-8-sig"))
    if not isinstance(record, dict):
        raise ValueError("Expected a JSON object")
    for key, value in live.items():
        if record.get(key) != value:
            raise ValueError("Evidence changed: " + key)
    for field in FIELDS:
        answer = record.get(field)
        if not isinstance(answer, str) or answer.strip().lower() in ("", "todo", "tbd", "?"):
            raise ValueError("Missing review note: " + field)
    print("Snapshot matches. Review the evidence and publication permission manually.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="Mergecraft 2.0.0")
    sub = parser.add_subparsers(dest="action", required=True)
    scout.register(sub)
    comparison.register(sub)
    dashboard.register(sub)
    setup = sub.add_parser("install", help="Preview or install the agent guides")
    setup.add_argument("agent", choices=TARGETS)
    setup.add_argument("--project", required=True)
    setup.add_argument("--apply", action="store_true")
    review = sub.add_parser("check", help="Check a local patch and its evidence")
    review.add_argument("--base", required=True)
    review.add_argument("--notes")
    args = parser.parse_args()
    if hasattr(args, "handler"):
        args.handler(args)
    elif args.action == "install":
        install(args.project, args.agent, args.apply)
    else:
        check(args.base, args.notes)


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit("Invalid input." if isinstance(error, (json.JSONDecodeError, UnicodeError)) else str(error))
    except (OSError, subprocess.CalledProcessError):
        sys.exit("Could not complete the local file or Git operation.")
