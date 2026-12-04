"""Block 3.3 — 5-bucket MECE failure breakdown of the dev-baseline run.

Every FAILED trial (final attempt status 'fail' or 'error') gets exactly ONE bucket: the first rule that fires.

  5a Harness / Infra Error        status == 'error' OR termination_reason in {'infra_error', 'max_turns'}
  4 Simulator / Ambiguity Breakdown   audit.sim_drift_evidence(...) fires OR audit.has_uncertainty(...)
  2 Tool Schema / Arg Error       a WRITE tool call returned "Error: ..." and no LATER call to the same tool name
                                  succeeded (the agent never recovered)
  1 Policy / Reasoning Violation  replaying the successful write calls in order on a fresh env, at least one
                                  violates policy_rules.check_action (evaluated on the DB *before* that call)
  5b Harness / Infra Error        some TOOL message contains "[truncated by harness]" AND the trajectory has no
                                  successful write call (the agent never saw the data it needed)
  3 Context / State Tracking Loss  the agent performed FEWER successful write calls than the golden answer has,
                                  or wrote to an order that no golden action touches
  Other                           none of the above (should stay < 15 %)

Evaluation order: 5a -> 4 -> 2 -> 1 -> 5b -> 3 -> Other (MECE by construction).
"""
from __future__ import annotations

from collections import Counter
from decimal import Decimal

from benchmarks.tau2_bench_lite import RetailEnv, WRITE_TOOLS, load_fresh_db

from . import audit
from .common import FAILURE_BUCKETS, OTHER_BUCKET, tool_calls_with_results, tool_messages, user_messages
from .ofat import final_attempts
from .policy_rules import check_action

TRUNC = "[truncated by harness]"


def classify_failure(rec: dict, task: dict, rules: dict, fresh_db: dict | None = None) -> tuple[str, str]:
    """Return (bucket, evidence) for ONE failed final attempt."""
    fresh_db = fresh_db or load_fresh_db()
    calls = tool_calls_with_results(rec)
    good_writes = audit.successful_write_calls(rec)
    reason = rec.get("termination_reason")
    if rec["status"] == "error" or reason in {"infra_error", "max_turns"}:
        return "Harness / Infra Error", f"status={rec['status']}, termination={reason}"
    drift = audit.sim_drift_evidence(rec, task, fresh_db, rules)
    if drift:
        return "Simulator / Ambiguity Breakdown", drift
    if audit.has_uncertainty(rec, rules):
        quote = next(text for text in user_messages(rec)
                     if any(marker in text.lower() for marker in rules["uncertainty_markers"]))
        return "Simulator / Ambiguity Breakdown", f"user uncertainty: {quote!r}"

    unrecovered = {}
    for call, result in calls:
        name = call["name"]
        if name not in WRITE_TOOLS or not result:
            continue
        if result.startswith("Error:"):
            unrecovered[name] = result
        elif not result.startswith("Error"):
            unrecovered.pop(name, None)
    if unrecovered:
        name, result = next(iter(unrecovered.items()))
        return "Tool Schema / Arg Error", f"{name} had no later successful call: {result}"

    env = RetailEnv()
    for call in good_writes:
        name, arguments = call["name"], call["arguments"]
        violated = check_action(env.db, name, arguments)
        if violated:
            return "Policy / Reasoning Violation", f"{name} on {arguments.get('order_id')} violates {', '.join(violated)}"
        env.call(name, arguments)

    if not good_writes:
        for msg in tool_messages(rec):
            if TRUNC in msg["content"]:
                return "Harness / Infra Error", f"{msg.get('name', 'tool')} {TRUNC} and no successful write"
    expected = task["golden_actions"]
    if len(good_writes) < len(expected):
        return "Context / State Tracking Loss", f"{len(good_writes)} successful writes, expected {len(expected)}"
    expected_orders = {action["arguments"].get("order_id") for action in expected}
    other_orders = {call["arguments"].get("order_id") for call in good_writes} - expected_orders
    if other_orders:
        return "Context / State Tracking Loss", f"wrote to unexpected order(s): {', '.join(sorted(map(str, other_orders)))}"
    return OTHER_BUCKET, "strict check failed after the expected write count and order targets"


def failure_breakdown(records: list[dict], tasks: dict, rules: dict) -> list[dict]:
    """One row per failed trial, sorted by (task_id, trial): task_id, trial, attempt, status, bucket, evidence."""
    fresh = load_fresh_db()
    rows = []
    for (tid, trial), r in sorted(final_attempts(records).items()):
        if r["status"] == "pass":
            continue
        bucket, ev = classify_failure(r, tasks[tid], rules, fresh)
        rows.append({"task_id": tid, "trial": trial, "attempt": r["attempt"], "status": r["status"],
                     "bucket": bucket, "evidence": ev})
    return rows


def prioritise(rows: list[dict], leverage: dict[str, float]) -> list[dict]:
    """Frequency x Fix-Leverage matrix. One row per bucket in FAILURE_BUCKETS + [OTHER_BUCKET] with keys
    bucket, count, share (= count / total failures, round 4), leverage, priority_score (= share * leverage,
    round 4), rank (1 = highest score; ties broken by higher count, then bucket name). Sorted by rank."""
    counts = Counter(row["bucket"] for row in rows)
    ranked = []
    for bucket in FAILURE_BUCKETS + [OTHER_BUCKET]:
        count = counts[bucket]
        share = count / len(rows) if rows else 0.0
        weight = leverage[bucket]
        ranked.append({"bucket": bucket, "count": count, "share": round(share, 4), "leverage": weight,
                       "priority_score": round(share * weight, 4)})
    # The denominator is common to all buckets. Compare weighted counts before rounding for display.
    ranked.sort(key=lambda row: (-row["count"] * Decimal(str(row["leverage"])), -row["count"], row["bucket"]))
    for rank, row in enumerate(ranked, 1):
        row["rank"] = rank
    return ranked
