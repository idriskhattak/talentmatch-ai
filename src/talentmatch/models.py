from dataclasses import dataclass


@dataclass(frozen=True)
class Candidate:
    identifier: str
    text: str


@dataclass(frozen=True)
class JobRequirement:
    skill: str


@dataclass(frozen=True)
class JobDescription:
    title: str
    description: str
    requirements: tuple[JobRequirement, ...]


@dataclass(frozen=True)
class Evidence:
    start: int
    end: int
    excerpt: str


@dataclass(frozen=True)
class SkillMatch:
    skill: str
    evidence: tuple[Evidence, ...]

    @property
    def matched(self) -> bool:
        return bool(self.evidence)


@dataclass(frozen=True)
class Report:
    matches: tuple[SkillMatch, ...]

    @property
    def coverage(self) -> float:
        return 100 * sum(item.matched for item in self.matches) / len(self.matches)
