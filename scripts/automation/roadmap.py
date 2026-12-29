"""Roadmap and log bookkeeping for the daily automation.

ROADMAP.md slice format (one slice per top-level list item):

    - [ ] S07 · Short title
      - acceptance criterion
      - acceptance criterion

Status marks: "[ ]" todo, "[x]" done, "[!]" blocked (skipped, see docs/blockers.md).

Commands:
    next                      print the next todo slice as JSON ({"done": true} when none left)
    set ID MARK               set a slice's mark: todo | done | blocked
    blocker ID KIND REASON    append to docs/blockers.md (KIND: blocked | transient)
    transient-count ID        print how many transient failures a slice has had
    log ID TITLE              append a fallback daily-log entry (lines read from stdin)
    has-log ID                exit 0 if docs/daily-log.md already mentions ID today
    summary                   print counts as JSON
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SLICE_RE = re.compile(r"^- \[(?P<mark>[ x!])\] (?P<id>S\d{2}) · (?P<title>.+?)\s*$")
MARKS = {"todo": " ", "done": "x", "blocked": "!"}


@dataclass(frozen=True)
class Slice:
    id: str
    title: str
    mark: str
    body: str
    line: int

    @property
    def slug(self) -> str:
        words = re.sub(r"[^a-z0-9]+", "-", self.title.lower()).strip("-").split("-")
        return "-".join(words[:6])


def parse(text: str) -> list[Slice]:
    lines = text.splitlines()
    slices: list[Slice] = []
    i = 0
    while i < len(lines):
        m = SLICE_RE.match(lines[i])
        if not m:
            i += 1
            continue
        body: list[str] = []
        j = i + 1
        while j < len(lines) and (lines[j].startswith("  ") or not lines[j].strip()):
            if lines[j].strip():
                body.append(lines[j].strip())
            j += 1
        slices.append(Slice(m["id"], m["title"], m["mark"], "\n".join(body), i))
        i = j
    ids = [s.id for s in slices]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate slice ids in ROADMAP.md")
    return slices


def next_slice(slices: list[Slice]) -> Slice | None:
    return next((s for s in slices if s.mark == " "), None)


def set_mark(text: str, slice_id: str, mark: str) -> str:
    lines = text.splitlines(keepends=True)
    for s in parse(text):
        if s.id == slice_id:
            lines[s.line] = re.sub(r"^- \[[ x!]\]", f"- [{mark}]", lines[s.line], count=1)
            return "".join(lines)
    raise KeyError(slice_id)


def today() -> str:
    return dt.datetime.now(dt.UTC).date().isoformat()


def append(path: Path, block: str) -> None:
    existing = path.read_text() if path.exists() else ""
    sep = (
        ""
        if existing.endswith("\n\n") or not existing
        else ("\n" if existing.endswith("\n") else "\n\n")
    )
    path.write_text(existing + sep + block.rstrip() + "\n")


def transient_count(blockers: str, slice_id: str) -> int:
    return len(re.findall(rf"\[transient\] {re.escape(slice_id)}\b", blockers))


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("next")
    sub.add_parser("summary")
    s = sub.add_parser("set")
    s.add_argument("id")
    s.add_argument("mark", choices=sorted(MARKS))
    b = sub.add_parser("blocker")
    b.add_argument("id")
    b.add_argument("kind", choices=["blocked", "transient"])
    b.add_argument("reason")
    t = sub.add_parser("transient-count")
    t.add_argument("id")
    lg = sub.add_parser("log")
    lg.add_argument("id")
    lg.add_argument("title")
    h = sub.add_parser("has-log")
    h.add_argument("id")
    args = p.parse_args(argv)

    roadmap = root / "ROADMAP.md"
    blockers = root / "docs" / "blockers.md"
    daily = root / "docs" / "daily-log.md"

    if args.cmd == "next":
        nxt = next_slice(parse(roadmap.read_text()))
        out = {"done": True} if nxt is None else {"done": False, **asdict(nxt), "slug": nxt.slug}
        print(json.dumps(out))
    elif args.cmd == "summary":
        slices = parse(roadmap.read_text())
        counts = {k: sum(1 for x in slices if x.mark == v) for k, v in MARKS.items()}
        print(json.dumps({"total": len(slices), **counts}))
    elif args.cmd == "set":
        roadmap.write_text(set_mark(roadmap.read_text(), args.id, MARKS[args.mark]))
    elif args.cmd == "blocker":
        append(blockers, f"- {today()} [{args.kind}] {args.id}: {args.reason}")
    elif args.cmd == "transient-count":
        print(transient_count(blockers.read_text() if blockers.exists() else "", args.id))
    elif args.cmd == "log":
        lines = [ln.strip() for ln in sys.stdin.read().splitlines() if ln.strip()][:5]
        bullet = "\n".join(f"- {ln}" for ln in lines) or "- (no summary provided)"
        append(daily, f"## {today()} · {args.id} · {args.title}\n\n{bullet}")
    elif args.cmd == "has-log":
        text = daily.read_text() if daily.exists() else ""
        return 0 if re.search(rf"^## {today()} · {re.escape(args.id)}\b", text, re.M) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
