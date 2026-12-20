import json
from pathlib import Path

import pymupdf
import pytest

from talentmatch.cli import main
from talentmatch.extraction import load_candidate
from talentmatch.matching import find_evidence, load_job, match
from talentmatch.models import Candidate, JobDescription, JobRequirement

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
BACKEND = EXAMPLES / "jobs/backend.json"


@pytest.mark.parametrize("skill,text,expected", [
    ("Java", "JavaScript javac _java Java8", False),
    ("SQL", "PostgreSQL NoSQL", False),
    ("SQL", "(sql),", True),
    ("Power BI", "Used POWER \n\t bi!", True),
    ("Power BI", "Power big", False),
    ("C++", "C++ developer", True),
    ("C", "C++ C#", False),
    ("C#", "Built in c#.", True),
    ("Node.js", "NodeXjs", False),
    ("REST APIs", "HTTP endpoints", False),
    ("Python", "No Python experience", True),
])
def test_boundaries(skill, text, expected):
    assert bool(find_evidence(text, skill)) is expected


def test_original_offsets_and_repeated_mentions():
    text = "Built Power\n BI reports. Used POWER BI."
    hits = find_evidence(text, "power bi")
    assert [text[h.start:h.end] for h in hits] == ["Power\n BI", "POWER BI"]
    assert hits[0].excerpt == text


@pytest.mark.parametrize("text,coverage", [
    ("Python PYTHON Docker", 40), ("Java", 0),
    ("Python FastAPI PostgreSQL Docker REST APIs", 100),
])
def test_coverage(text, coverage):
    report = match(Candidate("CV", text), load_job(BACKEND))
    assert report.coverage == coverage


def test_empty_job():
    with pytest.raises(ValueError):
        match(Candidate("CV", "SQL"), JobDescription("Test", "Test", ()))


@pytest.mark.parametrize("skills", [[], None, "SQL", [1], [" "], ["Power BI", "power  bi"]])
def test_invalid_requirements(tmp_path, skills):
    path = tmp_path / "job.json"
    path.write_text(json.dumps(dict(title="Role", description="Work", requirements=skills)))
    with pytest.raises(ValueError):
        load_job(path)


def test_txt(tmp_path):
    path = tmp_path / "CV.TXT"
    path.write_text("Résumé", encoding="utf-8-sig")
    assert load_candidate(path) == Candidate("CV", "Résumé")


def test_pdf(tmp_path):
    path = tmp_path / "CV.pdf"
    with pymupdf.open() as doc:
        for text in ("Python", "SQL"):
            doc.new_page().insert_text((72, 72), text)
        doc.save(path)
    assert load_candidate(path).text.split() == ["Python", "SQL"]


def test_blank_pdf(tmp_path):
    path = tmp_path / "CV.pdf"
    with pymupdf.open() as doc:
        doc.new_page()
        doc.save(path)
    with pytest.raises(ValueError, match="OCR"):
        load_candidate(path)


@pytest.mark.parametrize("filename,data", [
    ("bad.pdf", b"invalid"), ("blank.pdf", b""), ("blank.txt", b"  "),
    ("cv.doc", b"text"), ("bad.txt", b"\xff"),
])
def test_invalid_input(tmp_path, filename, data):
    path = tmp_path / filename
    path.write_bytes(data)
    with pytest.raises(ValueError):
        load_candidate(path)


def test_examples():
    cvs = list((EXAMPLES / "cvs").glob("*.txt"))
    jobs = list((EXAMPLES / "jobs").glob("*.json"))
    assert len(cvs) >= 10 and len(jobs) >= 3
    for cv in cvs:
        for job in jobs:
            assert 0 <= match(load_candidate(cv), load_job(job)).coverage <= 100


def test_cli(capsys):
    main([str(EXAMPLES / "cvs/CV02.txt"), str(BACKEND)])
    output = capsys.readouterr().out
    assert "20.00%" in output and "Used Python" in output
    assert "Unmatched skills: FastAPI, PostgreSQL, Docker, REST APIs" in output


def test_cli_missing_file(tmp_path, capsys):
    with pytest.raises(SystemExit) as error:
        main([str(tmp_path / "absent.txt"), str(BACKEND)])
    assert error.value.code == 2
    assert "error:" in capsys.readouterr().err
