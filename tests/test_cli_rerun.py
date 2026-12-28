from pathlib import Path

import pytest

from membench.adapters.baseline_fts5_adapter import BaselineFts5Adapter
from membench.build_adapter import ADAPTERS
from membench.cli import main

FIXTURE = Path(__file__).resolve().parent.parent / "corpora" / "fixture"


def _argv(out: Path, *, questions: Path = FIXTURE / "questions.jsonl") -> list[str]:
    return [
        "run",
        "--adapter",
        "baseline_fts5",
        "--corpus",
        str(FIXTURE / "corpus.jsonl"),
        "--questions",
        str(questions),
        "--out",
        str(out),
    ]


@pytest.mark.parametrize(
    "line",
    [
        "not json",
        '{"question_id": "q1"}',
        "[]",
        '{"question_id": "q1", "question": "?", "answer_conversation_id": "c99",'
        ' "strata": ["en", "conversation", "overlap", "old"]}',
    ],
)
def test_a_rejected_question_set_leaves_the_previous_run_alone(tmp_path: Path, line: str):
    out = tmp_path / "run"
    assert main(_argv(out)) == 0
    before = {path: path.read_bytes() for path in out.rglob("*") if path.is_file()}
    questions = tmp_path / "questions.jsonl"
    questions.write_text(line + "\n", encoding="utf-8")

    assert main([*_argv(out, questions=questions), "--force"]) == 2

    assert {path: path.read_bytes() for path in out.rglob("*") if path.is_file()} == before


class _CrashingQueryAdapter(BaselineFts5Adapter):
    def query(self, question: str, k: int, token_budget: int | None):
        raise RuntimeError("the system crashed mid-run")


def test_a_forced_rerun_that_crashes_leaves_no_old_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    out = tmp_path / "run"
    assert main(_argv(out)) == 0
    monkeypatch.setitem(ADAPTERS, "baseline_fts5", _CrashingQueryAdapter)

    with pytest.raises(RuntimeError, match="crashed mid-run"):
        main([*_argv(out), "--force"])

    assert not (out / "manifest.json").exists()
    assert not (out / "raw.jsonl").exists()


def test_a_lone_raw_file_is_not_overwritten_without_force(tmp_path: Path):
    out = tmp_path / "run"
    out.mkdir()
    (out / "raw.jsonl").write_text("kept\n", encoding="utf-8")

    assert main(_argv(out)) == 2

    assert (out / "raw.jsonl").read_text(encoding="utf-8") == "kept\n"
