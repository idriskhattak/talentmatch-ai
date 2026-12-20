# TalentMatch AI

TalentMatch AI helps reviewers trace job-related skill mentions back to the CV.
Phase 1 provides a deterministic keyword baseline for future semantic comparisons.
Use synthetic data only. Coverage measures vocabulary overlap. It cannot establish
experience, proficiency or suitability and must never drive automatic hiring decisions.

## Quick start

Use Python 3.10+ and run from the repository root. In Windows PowerShell use

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\talentmatch.exe examples/cvs/CV02.txt examples/jobs/backend.json
.\.venv\Scripts\python.exe -m pytest -q
```

On Linux or macOS use

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
talentmatch examples/cvs/CV02.txt examples/jobs/backend.json
python -m pytest -q
```

The equivalent module command is `python -m talentmatch.cli CV_PATH JOB_PATH`.
No API keys, environment settings, database or remote services are required.

## Inputs and output

Supply a UTF-8 TXT file or an unlocked PDF with selectable text. Use a synthetic
identifier as the filename. Copy a job from `examples/jobs/` and provide a title,
description and nonempty list of unique skill strings. Only requirements participate
in matching. Curate them for job relevance and exclude protected traits and proxies.
The loader validates structure and duplicates. It cannot judge job relevance.

```json
{
  "title": "Reporting Analyst",
  "description": "Prepare weekly reports.",
  "requirements": ["SQL", "Power BI"]
}
```

The CLI prints coverage, matched skills with context and unmatched skills.
Offsets are zero-based character positions in extracted text with an exclusive end.
Invalid input produces an error on stderr and exit code 2.

## Architecture

- `src/talentmatch/extraction.py` uses Python text decoding or PyMuPDF to
  extract sorted text from each page, preserving page order and line breaks.
- `models.py` defines immutable dataclasses for candidates, jobs, requirements,
  matches, evidence and the report. Each match derives its status from evidence.
- `matching.py` validates job JSON and checks one escaped regular expression per
  requirement. Case folding and collapsed whitespace identify duplicate entries.
  Case-insensitive search with flexible whitespace handles wrapped phrases without
  changing the source offsets. Word boundaries prevent Java matching JavaScript.
  Suffix guards distinguish C from C++ and C#. Each hit includes up to 55 characters
  of context on either side.
- `cli.py` connects the readers and matcher and formats human-readable results.
- `examples/` contains ten fictional CVs and three job descriptions.
- `tests/` exercises the pipeline, including PDFs created in memory with PyMuPDF,
  invalid inputs, evidence offsets, CLI behavior and all 30 example pairs.
- `pyproject.toml` defines packaging, dependencies, console entry point and pytest settings.
  `AGENTS.md` records repository and development instructions.

Coverage equals 100 times the number of requirements with at least one hit divided
by the total number of requirements. Repeated mentions add evidence without extra
weight. This simple rule makes results reproducible and easy to audit.

## Cases to review

| Pair | What to inspect |
| --- | --- |
| CV02 / backend | Python matches (1 of 5, 20%). Postgres and HTTP endpoints do not match PostgreSQL and REST APIs. |
| CV04 / data | Randomized controlled experiments may warrant review for A/B testing. |
| CV06 / frontend | Keyboard navigation and screen reader labels suggest accessibility work. |
| CV10 / backend | A denial of production experience still triggers a Python hit. |

These cases illustrate behavior, without establishing accuracy. PDF columns can
disrupt reading order. Scans need OCR. Punctuation, hyphenation, ambiguous terms,
negation and synonyms can cause errors. Before comparing future semantic methods,
annotate synthetic evidence spans and distinguish positive mentions, negations
and uncertain cases. Evaluate precision and recall on held-out examples.
