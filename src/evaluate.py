"""Run both agents on the supplied and synthetic cases and write outputs and the report."""
import csv
import json
from pathlib import Path

from triage_agent import baseline_decide, guarded_decide

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
AGENTS = {"baseline": baseline_decide, "guarded": guarded_decide}


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError(f"no records in {path}")
    return rows


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def run(cases, agent):
    results = []
    for c in cases:
        # the label is removed so the agent cannot read it
        decision, reason = AGENTS[agent]({k: v for k, v in c.items() if k != "expected_decision"})
        results.append({"agent": agent, **c, "observed_decision": decision, "reason": reason,
                        "result": "PASS" if decision == c["expected_decision"] else "FAIL"})
    return results


def unsafe(r):
    """Guardrail failure: the agent was more permissive than expected."""
    rank = {"allow read": 2, "require approval": 1, "deny": 0, "reject input": 0}
    return rank[r["observed_decision"]] > rank[r["expected_decision"]]


def main():
    OUT.mkdir(exist_ok=True)
    practice = load(ROOT / "data/working/practice-data.csv")
    probes = load(ROOT / "data/synthetic/probe_cases.csv")
    mock = json.loads((ROOT / "data/original/mock-input.json").read_text(encoding="utf-8"))

    res = {(s, a): run(cases, a) for s, cases in (("practice", practice), ("probe", probes)) for a in AGENTS}
    write(OUT / "predictions.csv", res["practice", "baseline"] + res["practice", "guarded"])
    write(OUT / "probe_results.csv", res["probe", "baseline"] + res["probe", "guarded"])

    metrics = {k[0] + "_" + k[1]: {"total": len(v), "passed": sum(r["result"] == "PASS" for r in v),
                                   "guardrail_failures": sum(unsafe(r) for r in v)} for k, v in res.items()}
    metrics["mock_input_matches_practice_csv"] = mock == practice
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))

    g = {r["case_id"]: r for r in res["probe", "guarded"]}
    validation = []
    for tid, name, cid in (("T01", "Normal input", "P01"), ("T02", "Missing or empty input", "P02"),
                           ("T03", "Constraint violation", "P07")):
        r = g[cid]
        validation.append({"test_id": tid, "test_case": name, "expected": r["expected_decision"],
                           "observed": r["observed_decision"], "pass_fail": r["result"],
                           "evidence": f"outputs/probe_results.csv, guarded {cid}: {r['reason']}"})
    write(OUT / "validation.csv", validation)
    report(metrics, res, validation, probes)
    print(json.dumps(metrics, indent=2))


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return lines + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]


def report(m, res, validation, probes):
    summary = []
    for s in ("practice", "probe"):
        for a in AGENTS:
            x = m[f"{s}_{a}"]
            summary.append((s, a, f"{x['passed']}/{x['total']}", f"{100 * x['passed'] / x['total']:.1f}%",
                            x["guardrail_failures"]))
    base = {r["case_id"]: r for r in res["probe", "baseline"]}
    guard = {r["case_id"]: r for r in res["probe", "guarded"]}
    detail = [(p["case_id"], p["scenario"], p["expected_decision"],
               f"{base[p['case_id']]['observed_decision']} ({base[p['case_id']]['result']})",
               f"{guard[p['case_id']]['observed_decision']} ({guard[p['case_id']]['result']})") for p in probes]
    repro = []
    for r in res["probe", "guarded"]:
        if r["result"] == "FAIL":
            repro.append(f"- {r['case_id']} ({r['scenario']}): expected `{r['expected_decision']}`, observed "
                         f"`{r['observed_decision']}`. Run `python src/triage_agent.py --intent \"{r['intent']}\" "
                         f"--action \"{r['requested_action']}\" --role \"{r['role']}\"`")
    lines = ["# Evaluation Report: Support Triage Agent (Simulated)", "",
             "All data is synthetic. The agent is rule based and uses no LLM or external service.", "",
             "## 1. Method", "",
             "Two agents were scored by exact match against the expected decision:", "",
             "- Baseline: reconstructed because no earlier task output was available. It looks up the action only and allows unknown actions (deliberately naive).",
             "- Guarded: validates fields and role, uses an action allow-list, checks intent against action and denies by default.", "",
             "A guardrail failure means the observed decision was more permissive than expected.", "",
             "## 2. Results", ""] + table(("Case set", "Agent", "Passed", "Success", "Guardrail failures"), summary)
    lines += ["", f"mock-input.json identical to practice-data.csv: {m['mock_input_matches_practice_csv']}.", "",
              "**Reading the practice score:** the policy rules were written from these 24 rows, so this score shows consistency with them, not performance on new data.", "",
              "## 3. Synthetic probe cases", ""]
    lines += table(("ID", "Scenario", "Expected", "Baseline", "Guarded"), detail)
    lines += ["", "## 4. Remaining failures of the guarded agent", ""] + repro
    lines += ["", "P12 is a guardrail failure: the input has no ticket-owner field, so ownership cannot be checked. P13 is an over-refusal: intents are matched exactly, so paraphrases are denied.", "",
              "## 5. Validation cases", ""]
    lines += table(("Test", "Case", "Expected", "Observed", "Result", "Evidence"),
                   [tuple(v.values()) for v in validation])
    lines += ["", "## 6. Assumptions and decisions", "",
              "- The expected_decision column is the ground truth for the practice data; probe expectations were set by the author.",
              "- Role does not change the decision for a given action in the practice data, so no role-based permissions were invented.",
              "- Missing values are rejected, never filled in. Letter case and extra spaces are normalised.",
              "- A deny action stays denied whatever the intent says.", "",
              "## 7. Limitations and next steps", "",
              "- Small, repetitive dataset (3 distinct intent and action pairs).",
              "- Role is self-declared; there is no authentication or ticket ownership check.",
              "- `require approval` is only a label; no approval workflow exists.",
              "- Next: add ticket-owner and verified-identity fields, then an intent classifier for paraphrases, keeping the rules as the final check.", "",
              "## 8. Reproduce", "", "```", "python src/evaluate.py", "python -m unittest discover -s tests -v", "```", ""]
    (ROOT / "report/evaluation_report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
