"""Build a self-contained, read-only dashboard from local snapshots."""
import base64
import hashlib
import json
import os
import sys
from pathlib import Path

import comparison
import scout
from deskdata import normalize

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / "examples"
UI = ROOT / "dashboard"


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field.")
        result[key] = value
    return result


def _load(source):
    try:
        raw = sys.stdin.buffer.read() if source == "-" else Path(source).read_bytes()
        return json.loads(raw, object_pairs_hook=_object)
    except (OSError, ValueError, RecursionError):
        raise ValueError("Cannot read the snapshot. Check the JSON and file location.") from None


def build(args):
    groups = (args.cohort, args.since, args.until)
    codes = (args.before_exit, args.after_exit)
    if args.demo:
        if any(x is not None for x in (args.snapshot, args.previous, args.compare, *groups, *codes)):
            raise ValueError("Demo mode uses only the bundled examples.")
        current, previous = DEMO / "queue.json", DEMO / "previous.json"
        groups = DEMO / "cohort.json", "2026-03-01", "2026-03-31"
        reports = DEMO / "before.json", DEMO / "after.json"
    else:
        if not args.snapshot:
            raise ValueError("Pass a snapshot file, - for stdin or --demo.")
        if not args.compare and any(x is not None for x in codes):
            raise ValueError("Exit codes require --compare.")
        if any(x is not None for x in groups) and not all(groups):
            raise ValueError("Use --cohort, --since and --until together.")
        current, previous, reports = args.snapshot, args.previous, args.compare
    if (current, previous, groups[0]).count("-") > 1:
        raise ValueError("Read at most one export from stdin.")
    items = normalize(_load(current), _load(previous) if previous is not None else None,
                      details=args.details or args.demo)
    data = {"rows": items, "demo": args.demo, "details": args.details,
            "history": previous is not None, "scout": None, "tests": None}
    if all(groups):
        source, start, end = groups
        data["scout"] = scout.cohort(_load(source), scout._date(start), scout._date(end))
    if reports:
        data["tests"] = comparison.compare_reports(*reports, before_exit=codes[0], after_exit=codes[1])
    return data


def render(data):
    """Only filtered data enters the document. Treat even opt-in titles as plain text."""
    template = (UI / "index.html").read_text(encoding="utf-8")
    script = (UI / "app.js").read_text(encoding="utf-8")
    css = (UI / "style.css").read_text(encoding="utf-8")
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return (template.replace("{{digest}}", digest).replace("{{style}}", css)
            .replace("{{script}}", script).replace("{{data}}", payload))


def _run(args):
    if Path(args.output).suffix.lower() != ".html":
        sys.exit("Choose an .html output file.")
    try:
        path = Path(args.output)
        page = render(build(args))
        # Never overwrite an existing report or follow a destination link.
        with open(path, "x", encoding="utf-8", newline="\n",
                  opener=lambda name, flags: os.open(name, flags, 0o600)) as stream:
            stream.write(page)
    except FileExistsError:
        sys.exit("Output already exists. Choose a new name with --output.")
    except OSError:
        sys.exit("Could not write dashboard. Check the directory and permissions.")
    except (ValueError, RecursionError):
        # Avoid echoing input paths or arbitrary content from malformed files.
        sys.exit("Invalid dashboard input. Check snapshot fields, dates and options with dashboard --help.")
    print("Dashboard written. Open the HTML file locally.")
    if args.details and not args.demo:
        print("Private report includes project names, PR numbers and titles. Keep it outside version control.")


def register(subparsers):
    parser = subparsers.add_parser("dashboard", help="Build a private offline PR dashboard",
                                   description=__doc__)
    parser.add_argument("snapshot", nargs="?", help="Current gh pr list JSON file or - for stdin")
    parser.add_argument("--previous", help="Earlier PR snapshot for changes")
    parser.add_argument("--demo", action="store_true", help="Use bundled synthetic data only")
    parser.add_argument("--details", action="store_true", help="Include repository names, numbers and titles")
    parser.add_argument("--cohort", help="GitHub issues or pulls export for Repository Scout")
    parser.add_argument("--since", help="First opening date, YYYY-MM-DD, inclusive")
    parser.add_argument("--until", help="Last opening date, YYYY-MM-DD, inclusive")
    parser.add_argument("--compare", nargs=2, metavar=("BEFORE", "AFTER"), help="Two test reports")
    parser.add_argument("--before-exit", help="Baseline runner exit code")
    parser.add_argument("--after-exit", help="Candidate runner exit code")
    parser.add_argument("-o", "--output", default="mergecraft.local.html", help="New HTML file (default mergecraft.local.html)")
    parser.set_defaults(handler=_run)
