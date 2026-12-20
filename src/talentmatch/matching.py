import json
import re
from pathlib import Path

from .models import Candidate, Evidence, JobDescription, JobRequirement, Report, SkillMatch


def normalize(value: str) -> str:
    return " ".join(value.split()).casefold()


def load_job(path: Path) -> JobDescription:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("Expected a job object")
    for field in ("title", "description"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            raise ValueError(f"Missing or invalid job {field}")
    skills = data.get("requirements")
    if not isinstance(skills, list) or not skills:
        raise ValueError("Provide a nonempty requirements list")
    if any(not isinstance(s, str) or not s.strip() for s in skills):
        raise ValueError("Requirements must be nonempty skill names")
    if len(set(map(normalize, skills))) != len(skills):
        raise ValueError("Duplicate job requirement")
    return JobDescription(
        data["title"], data["description"], tuple(JobRequirement(s.strip()) for s in skills)
    )


def find_evidence(text: str, skill: str) -> tuple[Evidence, ...]:
    """Match on original text so whitespace changes never invalidate offsets."""
    phrase = r"\s+".join(re.escape(word) for word in skill.split())
    pattern = re.compile(r"(?<!\w)" + phrase + r"(?![\w+#])", re.IGNORECASE)
    results = []
    for hit in pattern.finditer(text):
        start, end = hit.span()
        excerpt = text[max(0, start - 55):end + 55].strip()
        results.append(Evidence(start, end, excerpt))
    return tuple(results)


def match(candidate: Candidate, job: JobDescription) -> Report:
    if not job.requirements:
        raise ValueError("At least one skill is required")
    return Report(tuple(
        SkillMatch(req.skill, find_evidence(candidate.text, req.skill))
        for req in job.requirements
    ))
