"""Phallus Counter: offline outcome-only accounting."""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

CREDIT = "Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/@+-]{0,127}", re.ASCII)
OUTCOMES = ("failure", "success", "unscored")


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def summarize(lines):
    seen = {}
    totals = dict.fromkeys(OUTCOMES, 0)
    by_model = defaultdict(lambda: dict.fromkeys(OUTCOMES, 0))
    duplicates = 0
    for number, line in enumerate(lines, 1):
        if len(line) > 1024:
            raise ValueError(f"line {number}: record too long")
        if not line.strip():
            continue
        try:
            item = json.loads(line.decode("utf-8") if isinstance(line, bytes) else line,
                              object_pairs_hook=unique_fields)
            if type(item) is not dict or set(item) != {"id", "model", "outcome"}:
                raise ValueError("expected only id, model, outcome")
            ident, model, outcome = (item[key] for key in ("id", "model", "outcome"))
            if any(type(v) is not str or not LABEL.fullmatch(v) for v in (ident, model)):
                raise ValueError("invalid identifier or model label")
            if outcome not in OUTCOMES:
                raise ValueError("invalid outcome")
            entry = (model, outcome)
            if ident in seen:
                if seen[ident] != entry:
                    raise ValueError("conflicting duplicate ID")
                duplicates += 1
                continue
            seen[ident] = entry
            totals[outcome] += 1
            by_model[model][outcome] += 1
        except (ValueError, RecursionError) as exc:
            raise ValueError(f"line {number}: {exc}") from None

    def metrics(counts):
        failures, successes, unscored = (counts[k] for k in OUTCOMES)
        scored = failures + successes
        return dict(digital_peni=failures, failures=failures, successes=successes,
                    unscored=unscored, scored=scored, failure_to_success=f"{failures}:{successes}",
                    failures_per_success=dict(numerator=failures, denominator=successes) if successes else None,
                    failure_rate=dict(numerator=failures, denominator=scored) if scored else None)

    return dict(project="Phallus Counter", attribution=CREDIT, duplicate_records_ignored=duplicates,
                total=metrics(totals), by_model={k: metrics(v) for k, v in sorted(by_model.items())})


def report_text(report):
    def line(name, row):
        fraction = row["failure_rate"]
        rate = f"{fraction['numerator']}/{fraction['denominator']}" if fraction else "undefined"
        per_success = row["failure_to_success"] if row["successes"] else "undefined"
        return (f"{name}: {row['digital_peni']} digital peni; F:S {row['failure_to_success']}; "
                f"failures per success {per_success}; failure rate {rate}; "
                f"unscored {row['unscored']}")
    return "\n".join(["Phallus Counter", CREDIT, line("Total", report["total"]),
                      *(line(model, row) for model, row in report["by_model"].items()),
                      f"Exact duplicate records ignored: {report['duplicate_records_ignored']}"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog=CREDIT)
    parser.add_argument("input", help="UTF-8 JSONL file, or - for stdin")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)
    try:
        stream = sys.stdin.buffer if args.input == "-" else Path(args.input).open("rb")
        try:
            report = summarize(iter(lambda: stream.readline(1025), b""))
        finally:
            if args.input != "-":
                stream.close()
    except (OSError, ValueError) as exc:
        print(f"Phallus Counter: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.format == "json" else report_text(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
