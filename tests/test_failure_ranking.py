from lab20.common import FAILURE_BUCKETS, OTHER_BUCKET
from lab20.failures import prioritise


def test_prioritise_breaks_only_exact_score_ties():
    policy, _, _, _, infra = FAILURE_BUCKETS
    rows = [{"bucket": policy}] * 6 + [{"bucket": infra}] * 4
    leverage = dict.fromkeys([*FAILURE_BUCKETS, OTHER_BUCKET], 0.0)
    leverage.update({policy: 0.6, infra: 0.90001})

    ranked = prioritise(rows, leverage)

    assert ranked[0]["priority_score"] == ranked[1]["priority_score"] == 0.36
    assert [row["bucket"] for row in ranked[:2]] == [infra, policy]
