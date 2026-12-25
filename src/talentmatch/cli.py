import argparse
from pathlib import Path

from .extraction import load_candidate
from .matching import load_job, match


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Check skill mentions in a synthetic CV")
    parser.add_argument("cv", type=Path)
    parser.add_argument("job", type=Path)
    parser.add_argument("--compare", action="store_true", help="also retrieve related CV passages")
    parser.add_argument("--min-similarity", type=float, default=None, metavar="SCORE",
                        help="hide related passages below this cosine score (-1 to 1)")
    parser.add_argument("--offline", action="store_true", help="use only cached model files")
    args = parser.parse_args(argv)
    if not args.compare and (args.min_similarity is not None or args.offline):
        parser.error("--min-similarity and --offline require --compare")
    if args.min_similarity is not None and not -1 <= args.min_similarity <= 1:
        parser.error("similarity must be between -1 and 1")
    try:
        candidate = load_candidate(args.cv)
        job = load_job(args.job)
        report = match(candidate, job)
        if args.compare:
            from .semantic import load_encoder, retrieve

            results = retrieve(candidate, job, load_encoder(offline=args.offline))
    except (OSError, ValueError, RuntimeError) as exc:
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
    if args.compare:
        print("Closest passages by cosine similarity (even weak results can appear)")
        for item, result in zip(report.matches, results, strict=True):
            status = "yes" if item.matched else "no"
            label = f"  {item.skill} | keyword={status}"
            if args.min_similarity is not None and result.score < args.min_similarity:
                print(f"{label} | below filter")
                continue
            hit = result.passage
            print(f"{label} | cosine={result.score:.3f}")
            print(f"    [{hit.start}, {hit.end}) {hit.excerpt!r}")
    print("Mentions require human review and do not establish proficiency.")


if __name__ == "__main__":
    main()
