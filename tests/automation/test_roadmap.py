import io
import json
from pathlib import Path

import pytest
from scripts.automation import roadmap

SAMPLE = """# Roadmap

## Phase 0

- [x] S01 · First thing
  - criterion a
- [ ] S02 · Second thing, with Punctuation!
  - criterion b

  - criterion c
- [!] S03 · Skipped thing
- [ ] S04 · Fourth thing
"""


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "docs").mkdir()
    (tmp_path / "ROADMAP.md").write_text(SAMPLE)
    return tmp_path


def run(repo: Path, *args: str, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    code = roadmap.main(list(args), root=repo)
    return code, capsys.readouterr().out


def test_parse_reads_marks_titles_and_bodies() -> None:
    slices = roadmap.parse(SAMPLE)
    assert [(s.id, s.mark) for s in slices] == [
        ("S01", "x"),
        ("S02", " "),
        ("S03", "!"),
        ("S04", " "),
    ]
    assert slices[1].body == "- criterion b\n- criterion c"
    assert slices[1].slug == "second-thing-with-punctuation"


def test_parse_rejects_duplicate_ids() -> None:
    with pytest.raises(ValueError, match="duplicate"):
        roadmap.parse("- [ ] S01 · a\n- [ ] S01 · b\n")


def test_next_skips_done_and_blocked(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = run(repo, "next", capsys=capsys)
    assert json.loads(out)["id"] == "S02"


def test_next_reports_done_when_nothing_left(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (repo / "ROADMAP.md").write_text("- [x] S01 · a\n- [!] S02 · b\n")
    _, out = run(repo, "next", capsys=capsys)
    assert json.loads(out) == {"done": True}


def test_set_changes_only_target_line(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run(repo, "set", "S02", "done", capsys=capsys)
    text = (repo / "ROADMAP.md").read_text()
    assert "- [x] S02 · Second" in text
    assert "- [ ] S04 · Fourth" in text
    assert text.count("\n") == SAMPLE.count("\n")


def test_set_unknown_slice_raises() -> None:
    with pytest.raises(KeyError):
        roadmap.set_mark(SAMPLE, "S99", "x")


def test_blocker_and_transient_count(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run(repo, "blocker", "S02", "transient", "usage limit", capsys=capsys)
    run(repo, "blocker", "S02", "transient", "usage limit", capsys=capsys)
    run(repo, "blocker", "S04", "blocked", "CI failed 3 times", capsys=capsys)
    _, out = run(repo, "transient-count", "S02", capsys=capsys)
    assert out.strip() == "2"
    assert "[blocked] S04: CI failed 3 times" in (repo / "docs" / "blockers.md").read_text()


def test_log_and_has_log(
    repo: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    assert roadmap.main(["has-log", "S02"], root=repo) == 1
    monkeypatch.setattr("sys.stdin", io.StringIO("one\ntwo\n\nthree\n4\n5\n6\n"))
    run(repo, "log", "S02", "Second thing", capsys=capsys)
    text = (repo / "docs" / "daily-log.md").read_text()
    assert text.count("\n- ") == 5  # capped at five lines
    assert roadmap.main(["has-log", "S02"], root=repo) == 0


def test_summary(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = run(repo, "summary", capsys=capsys)
    assert json.loads(out) == {"total": 4, "todo": 2, "done": 1, "blocked": 1}
