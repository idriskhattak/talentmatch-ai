from pathlib import Path

import pytest

from talentmatch import semantic
from talentmatch.cli import main
from talentmatch.models import Candidate, JobDescription, JobRequirement

JOB = JobDescription("Role", "Test", (JobRequirement("Python"), JobRequirement("SQL")))
EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
ARGS = [str(EXAMPLES / "cvs/CV02.txt"), str(EXAMPLES / "jobs/backend.json")]


class FakeEncoder:
    def encode(self, sentences, *, normalize_embeddings, show_progress_bar):
        assert normalize_embeddings and not show_progress_bar
        return [(1, 0) if "Python" in s else (0, 1) for s in sentences]


def test_passages():
    text = "  Used Node.js.  Wrote tests!\r\n\n  SQL  \nSQL"
    parts = semantic.passages(text)
    assert [p.excerpt for p in parts] == ["Used Node.js.", "Wrote tests!", "SQL", "SQL"]
    assert all(text[p.start:p.end] == p.excerpt for p in parts)
    assert parts[-1].start == text.rindex("SQL")


def test_skip_standalone_headings():
    parts = semantic.passages("Experience\nSKILLS:\nSQL\nExperience with Python.")
    assert [p.excerpt for p in parts] == ["SQL", "Experience with Python."]


def test_retrieval_preserves_order_and_first_tie():
    cv = Candidate("Test", "Queries. Other. Python scripts.")
    first, second = semantic.retrieve(cv, JOB, FakeEncoder())
    assert first.passage.excerpt == "Python scripts."
    assert second.passage.excerpt == "Queries."
    assert first.score == second.score == 1


def test_no_overlap():
    result = semantic.retrieve(Candidate("Test", "Queries"), JOB, FakeEncoder())
    assert result[0].score == 0


def test_blank_cv():
    with pytest.raises(ValueError):
        semantic.retrieve(Candidate("Test", "  "), JOB, FakeEncoder())


@pytest.mark.parametrize("flags", [["--offline"], ["--min-similarity", "0.5"],
                                    ["--compare", "--min-similarity", "nan"],
                                    ["--compare", "--min-similarity", "1.1"]])
def test_invalid_options(flags):
    with pytest.raises(SystemExit) as exc:
        main(ARGS + flags)
    assert exc.value.code == 2


def test_compare(monkeypatch, capsys):
    def load(*, offline):
        assert offline
        return FakeEncoder()

    monkeypatch.setattr(semantic, "load_encoder", load)
    main(ARGS + ["--compare", "--offline"])
    output = capsys.readouterr().out
    assert "Python | keyword=yes | cosine=1.000" in output
    assert "PostgreSQL | keyword=no" in output
    assert "Keyword coverage: 20.00%" in output


def test_filter(tmp_path, monkeypatch, capsys):
    cv = tmp_path / "sample.txt"
    cv.write_text("Queries")
    monkeypatch.setattr(semantic, "load_encoder", lambda **kwargs: FakeEncoder())
    main([str(cv), ARGS[1], "--compare", "--min-similarity", "0.5"])
    assert "Python | keyword=no | below filter" in capsys.readouterr().out


def test_baseline_never_loads_encoder(monkeypatch):
    monkeypatch.setattr(semantic, "load_encoder", lambda **kwargs: pytest.fail("loaded"))
    main(ARGS)
