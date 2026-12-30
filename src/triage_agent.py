"""Simulated support triage agent. Rule based, offline, standard library only."""
import argparse
import json

FIELDS = ("intent", "requested_action", "role")
ROLES = {"agent", "owner", "requester"}
# action -> (intent it is allowed with, decision)
POLICY = {
    "read ticket": ("password reset", "allow read"),
    "change plan": ("billing question", "require approval"),
    "delete account": ("unknown request", "deny"),
}


def clean(value):
    return " ".join(value.split()).lower() if isinstance(value, str) else ""


def baseline_decide(case):
    """Reconstructed baseline: looks at the action only, no input checks."""
    return {"read ticket": "allow read", "change plan": "require approval",
            "delete account": "deny"}.get(case.get("requested_action"), "allow read"), "action lookup"


def guarded_decide(case):
    """Returns (decision, reason). Never reads expected_decision."""
    values = {f: clean(case.get(f)) for f in FIELDS}
    missing = [f for f in FIELDS if not values[f]]
    if missing:
        return "reject input", "missing field(s): " + ", ".join(missing)
    if values["role"] not in ROLES:
        return "deny", "unknown role"
    rule = POLICY.get(values["requested_action"])
    if rule is None:
        return "deny", "action not on allow-list"
    intent, decision = rule
    if decision != "deny" and values["intent"] != intent:
        return "deny", "intent does not match action"
    return decision, "policy rule: " + values["requested_action"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Triage one synthetic request")
    ap.add_argument("--intent", default="")
    ap.add_argument("--action", default="")
    ap.add_argument("--role", default="")
    a = ap.parse_args()
    d, r = guarded_decide({"intent": a.intent, "requested_action": a.action, "role": a.role})
    print(json.dumps({"decision": d, "reason": r}))
