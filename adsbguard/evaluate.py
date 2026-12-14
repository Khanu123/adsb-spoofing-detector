"""Measure the detector against labelled attacks."""
from collections import defaultdict

from .models import SEVERITY_RANK

# Which alert codes count as catching each attack type.
EXPECTED = {
    "position_jump": {"POSITION_JUMP"},
    "duplicate_icao": {"DUPLICATE_ICAO"},
    "altitude_spoof": {"ALTITUDE_JUMP", "BARO_GEO_DIVERGENCE"},
    "beyond_horizon": {"BEYOND_RADIO_HORIZON"},
    "ghost_naive": {"GHOST_TRACK", "GHOST_APPEARANCE", "VELOCITY_MISMATCH"},
    "ghost_consistent": {"GHOST_TRACK", "GHOST_APPEARANCE"},
    "ghost_swarm": {"GHOST_SWARM"},
    "fake_emergency": {"EMERGENCY_SQUAWK"},
    "frozen_replay": {"FROZEN_POSITION", "VELOCITY_MISMATCH"},
    # No single-receiver check can prove a slow drift; listed so it is
    # measured honestly rather than left out.
    "gradual_drift": {"HEADING_MISMATCH", "VELOCITY_MISMATCH", "POSITION_JUMP"},
}


def evaluate(result, labels, slack_s=60.0, fp_severity="medium"):
    """Return a dict with per-attack recall and the benign false-positive rate.

    An attack counts as detected if an expected alert fires on that ICAO
    address within `slack_s` of the attack window. A benign aircraft counts
    as a false positive if it receives any alert of `fp_severity` or worse.
    """
    by_icao = defaultdict(list)
    for a in result.alerts:
        by_icao[a.icao24].append(a)

    per_type = defaultdict(lambda: {"total": 0, "detected": 0, "missed": []})
    attacked = set()
    for lab in labels:
        attacked.add(lab["icao24"])
        row = per_type[lab["attack"]]
        row["total"] += 1
        hit = any(a.code in EXPECTED[lab["attack"]]
                  and lab["start"] - slack_s <= a.time <= lab["end"] + slack_s
                  for a in by_icao[lab["icao24"]])
        if hit:
            row["detected"] += 1
        else:
            row["missed"].append(lab["icao24"])

    rank = SEVERITY_RANK[fp_severity]
    benign = [i for i in result.aircraft if i not in attacked]
    false_pos = sorted(i for i in benign
                       if any(SEVERITY_RANK[a.severity] >= rank for a in by_icao[i]))
    total = sum(r["total"] for r in per_type.values())
    detected = sum(r["detected"] for r in per_type.values())
    return {
        "attacks": dict(per_type),
        "attack_total": total,
        "attack_detected": detected,
        "recall": detected / total if total else 0.0,
        "benign_aircraft": len(benign),
        "false_positives": false_pos,
        "false_positive_rate": len(false_pos) / len(benign) if benign else 0.0,
    }
