# TalentMatch AI

TalentMatch AI helps reviewers trace job-related skill mentions back to the CV.
Phase 1 provides a deterministic keyword baseline. Phase 2 adds optional semantic
retrieval beside the original results.
Use synthetic data only. Coverage measures vocabulary overlap. It cannot establish
experience, proficiency or suitability and must never drive automatic hiring decisions.

## Quick start

Use Python 3.10+ and run from the repository root. In Windows PowerShell use

```powershell
py -3.12 -m venv .venv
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
Keyword mode requires no API keys, database or remote services.

## Phase 2 comparison

In the project environment, install the optional dependencies and run a comparison.
On Windows use these PowerShell commands from the repository root.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev,semantic]"
.\.venv\Scripts\talentmatch.exe examples/cvs/CV02.txt examples/jobs/backend.json --compare
.\.venv\Scripts\python.exe -m pytest -q tests/test_pipeline.py tests/test_semantic.py tests/minilm_integration.py
```

On an activated Linux or macOS environment use `python -m pip install -e ".[dev,semantic]"`
and append `--compare` to the quick start command. The first comparison downloads
the pinned sentence-transformers/all-MiniLM-L6-v2 weights from Hugging Face if
needed. CV encoding runs locally on CPU. Use `--compare --offline` with cached
weights. The explicit integration test requires cached weights. Regular pytest
uses a small deterministic stand-in to test retrieval without model dependencies.

`src/talentmatch/semantic.py` splits extracted text at line and sentence boundaries,
keeping original character offsets and skipping common standalone section headings.
It encodes skills and passages together as
unit-length vectors. Their dot product gives cosine similarity from -1 to 1.
Each skill gets the highest-scoring passage, with ties resolved in document order.
Keyword status appears alongside the score so reviewers can inspect disagreements.

Even an unrelated document has a closest passage. Use `--min-similarity 0.4` with
`--compare` to hide weaker results. This example filter has no validation as a
decision threshold. Scores measure textual relatedness, never a probability of
skill or a percentage of job fit. They leave keyword coverage unchanged.
Headers and negations can surface, line breaks can split context and the model
can truncate long passages. Review the full synthetic CV before interpreting a hit.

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

PDF columns can disrupt reading order. Scans need OCR. Punctuation, hyphenation,
ambiguous terms, negation and synonyms can cause errors.

### Human review worksheet

`examples/review.csv` has 150 unlabeled rows, one per CV, job and skill.
Before viewing model outputs, read each synthetic CV and label textual evidence
as supported, negated, unclear or absent. Copy an exact excerpt when available.
Document disagreements in notes. A supported label describes what the text
claims. It cannot verify proficiency. Keep separate CVs for tuning and evaluation
and report precision and recall only after independent review.
