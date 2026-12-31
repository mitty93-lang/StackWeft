#!/usr/bin/env python3
"""RiskRadar 2.1.3 Offline Reporting Edition.

Original RiskRadar: Adam Rivers, Hello Security LLC Research Labs.
Offline edition prepared for StackWeft, Synthicsoft Labs LLC.
"""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

VERSION = "2.1.3-offline.1"
LEVELS = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}
STATUSES = {"open", "in_progress", "accepted", "resolved"}
FIELDS = ("id", "title", "severity", "status", "owner", "evidence", "remediation")


def normalize(rows):
    findings = []
    seen = set()
    for number, raw in enumerate(rows, 1):
        if not isinstance(raw, dict):
            raise ValueError(f"Finding {number} must be an object")
        row = {}
        for field in FIELDS:
            value = raw.get(field, "")
            if not isinstance(value, str):
                raise ValueError(f"Finding {number}: {field} must be text")
            row[field] = value.strip()
        row["severity"] = row["severity"].lower()
        row["status"] = row["status"].lower()
        if not row["id"] or not row["title"]:
            raise ValueError(f"Finding {number}: id and title are required")
        if row["id"] in seen:
            raise ValueError(f"Finding {number}: duplicate id {row['id']}")
        if row["severity"] not in LEVELS or row["status"] not in STATUSES:
            raise ValueError(f"Finding {number}: invalid severity or status")
        seen.add(row["id"])
        findings.append(row)
    return sorted(findings, key=lambda x: (-LEVELS[x["severity"]], x["id"]))


def load_findings(path):
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
    elif path.suffix.lower() == ".json":
        rows = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(rows, dict):
            rows = rows.get("findings")
        if not isinstance(rows, list):
            raise ValueError("JSON must contain a findings list")
    else:
        raise ValueError("Input must be a local CSV or JSON file")
    return normalize(rows)


def summarize(findings):
    unresolved = [x for x in findings if x["status"] != "resolved"]
    severity = Counter(x["severity"] for x in unresolved)
    status = Counter(x["status"] for x in findings)
    return {
        "version": VERSION,
        "total": len(findings),
        "unresolved": len(unresolved),
        "unresolved_by_severity": {k: severity[k] for k in LEVELS},
        "by_status": {k: status[k] for k in sorted(STATUSES)},
        "risk_points": sum(LEVELS[x["severity"]] for x in unresolved),
        "findings": findings,
    }


def markdown(report):
    out = ["# RiskRadar offline risk register", "",
           f"Total findings: {report['total']}",
           f"Unresolved: {report['unresolved']}",
           f"Risk points: {report['risk_points']}", "",
           "## Unresolved by severity", ""]
    out.extend(f"- {k.capitalize()}: {v}" for k, v in report["unresolved_by_severity"].items())
    out.extend(["", "## Findings", ""])
    for row in report["findings"]:
        out.extend([f"### {row['id']} — {row['title']}", "",
                    f"- Severity: {row['severity']}",
                    f"- Status: {row['status']}",
                    f"- Owner: {row['owner'] or '(unassigned)'}",
                    f"- Evidence: {row['evidence'] or '(not recorded)'}",
                    f"- Remediation: {row['remediation'] or '(not recorded)'}", ""])
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Make a local risk register report from recorded findings.")
    parser.add_argument("input", type=Path, help="Local CSV or JSON findings file")
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument("--output", type=Path, help="Optional new local output file")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args(argv)
    try:
        report = summarize(load_findings(args.input))
        rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n" if args.format == "json" else markdown(report)
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(rendered)
        else:
            sys.stdout.write(rendered)
        return 0
    except (OSError, ValueError, csv.Error) as exc:
        print(f"RiskRadar: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
