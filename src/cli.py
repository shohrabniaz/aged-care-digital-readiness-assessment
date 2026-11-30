"""Command-line interface for the Aged Care Digital Readiness Assessment.

Examples
--------
Run against the bundled synthetic sample and print the report::

    python -m src.cli sample

Write a blank response template to fill in::

    python -m src.cli template --out my_responses.yaml

Score a completed response file and write JSON + Markdown reports::

    python -m src.cli run --responses my_responses.yaml --out output
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from . import PROJECT_SLUG, __version__
from .engine import ResponseError
from .framework import DEFAULT_SAMPLE_RESPONSES_PATH, FrameworkError
from .report import result_to_dict, result_to_markdown
from .service import AssessmentService

ROOT = Path(__file__).resolve().parents[1]


def _print_summary(result) -> None:
    print(f"Overall maturity: {result.overall_percent}% ({result.overall_level_label})")
    print(f"Answered {result.answered} / {result.total} questions")
    print("Domain scores:")
    for d in result.domain_scores:
        flag = "  GAP" if d.is_gap else ""
        print(f"  - {d.name}: {d.percent}%{flag}")
    quick = [it for it in result.roadmap if it.priority == "quick win"]
    if quick:
        print("Top quick wins:")
        for it in quick[:5]:
            print(f"  - [{it.question_id}] {it.recommendation}")


def _cmd_run(args: argparse.Namespace) -> int:
    service = AssessmentService(framework_path=args.framework)
    result = service.assess_file(args.responses)
    if args.format == "json":
        print(json.dumps(result_to_dict(result), indent=2))
    elif args.format == "markdown":
        print(result_to_markdown(result))
    else:
        _print_summary(result)
    if args.out is not None:
        paths = service.write_reports(result, args.out)
        print(f"Wrote {paths['json']} and {paths['markdown']}", file=sys.stderr)
    return 0


def _cmd_sample(args: argparse.Namespace) -> int:
    args.responses = DEFAULT_SAMPLE_RESPONSES_PATH
    print("NOTE: using bundled SYNTHETIC sample data (not real results).", file=sys.stderr)
    return _cmd_run(args)


def _cmd_template(args: argparse.Namespace) -> int:
    service = AssessmentService(framework_path=args.framework)
    template = service.blank_template()
    text = yaml.safe_dump(template, sort_keys=False, allow_unicode=True)
    if args.out is not None:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"Wrote blank template to {args.out}", file=sys.stderr)
    else:
        print(text)
    return 0


def _cmd_version(_args: argparse.Namespace) -> int:
    print(PROJECT_SLUG, __version__)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="aged-care-readiness",
        description="Digital readiness maturity assessment for aged/community care providers.",
    )
    p.add_argument(
        "--framework",
        type=Path,
        default=None,
        help="Path to a framework YAML file (defaults to the bundled framework).",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    run_p = sub.add_parser("run", help="Score a completed response file.")
    run_p.add_argument("--responses", type=Path, required=True, help="Path to responses YAML/JSON.")
    run_p.add_argument("--out", type=Path, default=None, help="Directory to write JSON + Markdown reports.")
    run_p.add_argument(
        "--format",
        choices=["summary", "json", "markdown"],
        default="summary",
        help="What to print to stdout (default: summary).",
    )
    run_p.set_defaults(func=_cmd_run)

    sample_p = sub.add_parser("sample", help="Run against the bundled synthetic sample.")
    sample_p.add_argument("--out", type=Path, default=None, help="Directory to write reports.")
    sample_p.add_argument("--format", choices=["summary", "json", "markdown"], default="summary")
    sample_p.set_defaults(func=_cmd_sample)

    tmpl_p = sub.add_parser("template", help="Emit a blank response template.")
    tmpl_p.add_argument("--out", type=Path, default=None, help="File to write the template to.")
    tmpl_p.set_defaults(func=_cmd_template)

    ver_p = sub.add_parser("version", help="Show package version.")
    ver_p.set_defaults(func=_cmd_version)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ResponseError, FrameworkError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except FileNotFoundError as exc:
        print(f"Error: file not found: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
