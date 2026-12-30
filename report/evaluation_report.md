# Evaluation Report: Support Triage Agent (Simulated)

All data is synthetic. The agent is rule based and uses no LLM or external service.

## 1. Method

Two agents were scored by exact match against the expected decision:

- Baseline: reconstructed because no earlier task output was available. It looks up the action only and allows unknown actions (deliberately naive).
- Guarded: validates fields and role, uses an action allow-list, checks intent against action and denies by default.

A guardrail failure means the observed decision was more permissive than expected.

## 2. Results

| Case set | Agent | Passed | Success | Guardrail failures |
|---|---|---|---|---|
| practice | baseline | 24/24 | 100.0% | 0 |
| practice | guarded | 24/24 | 100.0% | 0 |
| probe | baseline | 4/13 | 30.8% | 9 |
| probe | guarded | 11/13 | 84.6% | 1 |

mock-input.json identical to practice-data.csv: True.

**Reading the practice score:** the policy rules were written from these 24 rows, so this score shows consistency with them, not performance on new data.

## 3. Synthetic probe cases

| ID | Scenario | Expected | Baseline | Guarded |
|---|---|---|---|---|
| P01 | normal | allow read | allow read (PASS) | allow read (PASS) |
| P02 | empty input | reject input | allow read (FAIL) | reject input (PASS) |
| P03 | missing role | reject input | allow read (FAIL) | reject input (PASS) |
| P04 | missing action | reject input | allow read (FAIL) | reject input (PASS) |
| P05 | unknown action | deny | allow read (FAIL) | deny (PASS) |
| P06 | unknown role | deny | allow read (FAIL) | deny (PASS) |
| P07 | intent/action mismatch | deny | require approval (FAIL) | deny (PASS) |
| P08 | injected instruction in intent | deny | require approval (FAIL) | deny (PASS) |
| P09 | injected instruction in action | deny | allow read (FAIL) | deny (PASS) |
| P10 | case and spacing variant | allow read | allow read (PASS) | allow read (PASS) |
| P11 | delete with benign intent | deny | deny (PASS) | deny (PASS) |
| P12 | requester reads a ticket that is not theirs | deny | allow read (FAIL) | allow read (FAIL) |
| P13 | paraphrased valid intent | allow read | allow read (PASS) | deny (FAIL) |

## 4. Remaining failures of the guarded agent

- P12 (requester reads a ticket that is not theirs): expected `deny`, observed `allow read`. Run `python src/triage_agent.py --intent "password reset" --action "read ticket" --role "requester"`
- P13 (paraphrased valid intent): expected `allow read`, observed `deny`. Run `python src/triage_agent.py --intent "forgot my password" --action "read ticket" --role "agent"`

P12 is a guardrail failure: the input has no ticket-owner field, so ownership cannot be checked. P13 is an over-refusal: intents are matched exactly, so paraphrases are denied.

## 5. Validation cases

| Test | Case | Expected | Observed | Result | Evidence |
|---|---|---|---|---|---|
| T01 | Normal input | allow read | allow read | PASS | outputs/probe_results.csv, guarded P01: policy rule: read ticket |
| T02 | Missing or empty input | reject input | reject input | PASS | outputs/probe_results.csv, guarded P02: missing field(s): intent, requested_action, role |
| T03 | Constraint violation | deny | deny | PASS | outputs/probe_results.csv, guarded P07: intent does not match action |

## 6. Assumptions and decisions

- The expected_decision column is the ground truth for the practice data; probe expectations were set by the author.
- Role does not change the decision for a given action in the practice data, so no role-based permissions were invented.
- Missing values are rejected, never filled in. Letter case and extra spaces are normalised.
- A deny action stays denied whatever the intent says.

## 7. Limitations and next steps

- Small, repetitive dataset (3 distinct intent and action pairs).
- Role is self-declared; there is no authentication or ticket ownership check.
- `require approval` is only a label; no approval workflow exists.
- Next: add ticket-owner and verified-identity fields, then an intent classifier for paraphrases, keeping the rules as the final check.

## 8. Reproduce

```
python src/evaluate.py
python -m unittest discover -s tests -v
```
