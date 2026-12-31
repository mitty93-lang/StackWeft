# RiskRadar — Offline Reporting Edition

**Version:** 2.1.3-offline.1  
**Original project:** Adam Rivers, Hello Security LLC Research Labs  
**StackWeft edition:** Synthicsoft Labs LLC

RiskRadar turns locally recorded cybersecurity findings into a prioritized risk register, an unresolved-severity breakdown, and a remediation report. This edition accepts existing CSV or JSON findings and operates entirely on local files, without network access, remote checks, or external dependencies.

## Usage

Requires Python 3.9 or newer.

```sh
python riskradar.py example.json
python riskradar.py example.json --format json --output report.json
python riskradar.py example.json --output report.md
python -m unittest -v
```

Input: a JSON list of findings (or an object containing a `findings` list), or a CSV with these headers:

```text
id,title,severity,status,owner,evidence,remediation
```

Severity: critical, high, medium, low, info. Status: open, in_progress, accepted, resolved. IDs must be unique. Risk points are a simple internal register score (4, 3, 2, 1, 0 by severity); resolved items are excluded. The report is not a certification or an external assessment. Evidence and severity are taken from the supplied register. Output files are created without overwriting existing files.

The original RiskRadar source is a separate artifact; this standalone edition implements the offline recording and reporting workflow.
