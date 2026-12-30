# Support Triage Agent: Evaluation (Task 04)

Simulated project on synthetic data. No API keys, network or real records.

## Setup
Python 3.9 or later. No packages to install. Run from this folder.

    python src/evaluate.py                   # regenerates outputs/ and the Markdown report
    python -m unittest discover -s tests -v  # tests
    python src/triage_agent.py --intent "billing question" --action "change plan" --role owner

## Workflow
data/original (untouched) -> data/working (copy, unchanged content) + data/synthetic (13 probe cases)
-> src/evaluate.py -> outputs/ and report/evaluation_report.md

The PDF in report/ is a formatted copy of the Markdown report; evaluate.py does not rebuild it.

## Files
- report/evaluation_report.pdf and .md: the deliverable
- outputs/validation.csv: T01 to T03 in the supplied template format
- outputs/predictions.csv: 24 practice cases, both agents
- outputs/probe_results.csv: synthetic probes, both agents
- outputs/metrics.json, outputs/test_log.txt, outputs/demo_log.txt: evidence

Assumptions and limitations are in sections 6 and 7 of the report.
