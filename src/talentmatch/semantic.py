"""Retrieve related passages for human review using normalized embeddings."""

import math
import re
from dataclasses import dataclass
from typing import Protocol, Sequence

from .models import Candidate, Evidence, JobDescription

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
HEADINGS = {"experience", "work experience", "selected project", "selected projects",
            "skills", "technical skills", "education", "summary", "projects"}


class Encoder(Protocol):
    def encode(self, sentences: list[str], *, normalize_embeddings: bool,
               show_progress_bar: bool) -> Sequence[Sequence[float]]: ...


@dataclass(frozen=True)
class Retrieval:
    score: float
    passage: Evidence


def load_encoder(*, offline: bool = False) -> Encoder:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError("Install semantic dependencies with pip install -e '.[semantic]'") from exc
    try:
        return SentenceTransformer(MODEL, revision=REVISION, device="cpu",
                                   local_files_only=offline, trust_remote_code=False)
    except (OSError, ValueError, RuntimeError) as exc:
        raise RuntimeError("Cannot load MiniLM. Check the model cache or run online once.") from exc


def passages(text: str) -> list[Evidence]:
    """Keep exact source spans for sentence and line boundaries."""
    spans = []
    for part in re.finditer(r"\S.*?(?:(?<=[.!?])(?=\s)|(?=[\r\n]|\Z))", text):
        excerpt = part.group().rstrip()
        if excerpt.casefold().rstrip(":") in HEADINGS:
            continue
        spans.append(Evidence(part.start(), part.start() + len(excerpt), excerpt))
    return spans


def retrieve(candidate: Candidate, job: JobDescription, encoder: Encoder) -> list[Retrieval]:
    """Return one nearest passage per requirement, breaking ties in source order."""
    chunks = passages(candidate.text)
    skills = [req.skill for req in job.requirements]
    if not chunks or not skills:
        raise ValueError("Semantic comparison requires CV text and job requirements")
    inputs = skills + [chunk.excerpt for chunk in chunks]
    vectors = encoder.encode(inputs, normalize_embeddings=True, show_progress_bar=False)
    if len(vectors) != len(inputs) or not len(vectors[0]):
        raise ValueError("Unexpected embedding shape")
    results = []
    for query in vectors[:len(skills)]:
        # For unit vectors the dot product equals cosine similarity.
        scores = [
            sum(float(x) * float(y) for x, y in zip(query, vector, strict=True))
            for vector in vectors[len(skills):]
        ]
        if not all(map(math.isfinite, scores)):
            raise ValueError("Invalid cosine similarity")
        index = max(range(len(scores)), key=scores.__getitem__)
        results.append(Retrieval(max(-1.0, min(1.0, scores[index])), chunks[index]))
    return results
