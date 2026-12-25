"""Run explicitly with pytest tests/minilm_integration.py after caching MiniLM."""

from pathlib import Path

from talentmatch.extraction import load_candidate
from talentmatch.matching import load_job
from talentmatch.semantic import load_encoder, retrieve


def test_cached_model_on_all_examples():
    encoder = load_encoder(offline=True)
    root = Path(__file__).resolve().parents[1] / "examples"
    jobs = [load_job(path) for path in (root / "jobs").glob("*.json")]
    cvs = [load_candidate(path) for path in (root / "cvs").glob("*.txt")]
    assert len(cvs) * len(jobs) >= 30
    for cv in cvs:
        for job in jobs:
            results = retrieve(cv, job, encoder)
            assert len(results) == len(job.requirements)
            for result in results:
                hit = result.passage
                assert cv.text[hit.start:hit.end] == hit.excerpt
                assert -1 <= result.score <= 1
