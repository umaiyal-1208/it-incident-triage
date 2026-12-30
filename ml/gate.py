"""Release criteria. This one function decides registration, both locally and in the cloud."""

CRITERIA = {
    # Balanced quality over all teams, so a busy team cannot hide a weak one.
    "macro_f1": 0.80,
    # No single team may have most of its tickets sent elsewhere.
    "min_team_recall": 0.60,
    # Must clearly beat always guessing the most common team.
    "gain_over_baseline": 0.40,
    # Fewer test tickets than this makes the numbers above unreliable.
    "test_rows": 100,
}


def check(metrics):
    """Return the gate result. A missing or NaN metric fails (NaN >= x is False)."""
    failures = [
        f"{name}={metrics.get(name)} is below the required {minimum}"
        for name, minimum in CRITERIA.items()
        if not (metrics.get(name) is not None and metrics[name] >= minimum)
    ]
    return {"passed": 0 if failures else 1, "failures": failures, "criteria": CRITERIA}
