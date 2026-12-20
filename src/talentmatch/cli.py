import argparse
from pathlib import Path

from .extraction import load_candidate
from .matching import load_job, match


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Check skill mentions in a synthetic CV")
    parser.add_argument("cv", type=Path)
    parser.add_argument("job", type=Path)
    args = parser.parse_args(argv)
    try:
        candidate = load_candidate(args.cv)
        job = load_job(args.job)
        report = match(candidate, job)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    print(f"{candidate.identifier} | {job.title}")
    print(f"Keyword coverage: {report.coverage:.2f}%")
    print("Matched skills")
    for item in report.matches:
        if item.matched:
            print(f"  {item.skill}")
            for hit in item.evidence:
                print(f"    [{hit.start}, {hit.end}) {hit.excerpt!r}")
    missing = [item.skill for item in report.matches if not item.matched]
    print("Unmatched skills:", ", ".join(missing) or "(none)")
    print("Mentions require human review and do not establish proficiency.")


if __name__ == "__main__":
    main()
