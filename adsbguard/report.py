"""Write findings as an analyst-ready Markdown report and as JSON."""
import json
from collections import Counter
from datetime import datetime, timezone

from .engine import ATTACK_TECHNIQUE
from .models import SEVERITY_RANK

RESPONSE = {
    "GHOST_TRACK": "Cross-check with primary radar or multilateration (MLAT). If there is no "
                   "primary return, treat as a ghost and remove it from the controller's picture.",
    "GHOST_APPEARANCE": "Confirm with primary radar/MLAT and check for a nearby airfield or "
                        "helicopter site missing from the airport list.",
    "GHOST_DISAPPEARANCE": "Check whether the aircraft landed at an unlisted airfield or flew "
                           "into a coverage gap before escalating.",
    "GHOST_SWARM": "Treat as a denial-of-view attack. Alert the supervisor, fall back to primary "
                   "radar, and look for a transmitter near the swarm's centre.",
    "POSITION_JUMP": "Compare with the aircraft's previous track and MLAT; contact the crew via "
                     "ATC if the jump persists.",
    "DUPLICATE_ICAO": "Identify which track matches the filed flight plan and primary radar; the "
                      "other is an impostor using a copied address.",
    "ALTITUDE_JUMP": "Ask ATC to confirm altitude with the crew (Mode C readback) before relying "
                     "on it for separation.",
    "BARO_GEO_DIVERGENCE": "Possible altitude tampering or a faulty altimeter: confirm with crew.",
    "BEYOND_RADIO_HORIZON": "Physically impossible reception: treat as spoofed and look for a "
                            "local transmitter.",
    "VELOCITY_MISMATCH": "Movement does not match reported speed; verify with MLAT.",
    "HEADING_MISMATCH": "Movement does not match reported heading; verify with MLAT.",
    "FROZEN_POSITION": "Likely replay of old messages; verify the aircraft's real position.",
    "EMERGENCY_SQUAWK": "Do not act on ADS-B alone: confirm the emergency with ATC/crew by voice.",
    "INVALID_IDENTITY": "Check the ICAO address against registration databases.",
}


def utc(t):
    return datetime.fromtimestamp(t, tz=timezone.utc).strftime("%H:%M:%S")


def utc_full(t):
    return datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def to_json(result, path):
    data = {
        "capture": {"start": result.capture_start, "end": result.capture_end,
                    "receiver": {"lat": result.receiver.lat, "lon": result.receiver.lon}},
        "aircraft": [{"icao24": a.icao24, "callsign": a.callsign, "messages": a.messages,
                      "trust": a.trust, "verdict": a.verdict,
                      "alerts": [x.code for x in a.alerts]}
                     for a in sorted(result.aircraft.values(), key=lambda a: a.trust)],
        "alerts": [dict(a.to_dict(), technique=ATTACK_TECHNIQUE.get(a.code, ""))
                   for a in result.alerts],
    }
    with open(path, "w") as fh:
        json.dump(data, fh, indent=2)


def to_markdown(result, path, evaluation=None, title="ADS-B Integrity Report"):
    ac = result.aircraft
    sev = Counter(a.severity for a in result.alerts)
    verdicts = Counter(a.verdict for a in ac.values())
    lines = [f"# {title}", "",
             f"**Capture:** {utc_full(result.capture_start)} to {utc(result.capture_end)} UTC  ",
             f"**Receiver:** {result.receiver.lat:.4f}, {result.receiver.lon:.4f} "
             f"(antenna {result.receiver.height_m:.0f} m)  ",
             f"**Aircraft seen:** {len(ac)}  ",
             f"**Messages:** {sum(a.messages for a in ac.values()):,}", "",
             "## Summary", "",
             "| Verdict | Aircraft |", "|---|---|"]
    for v in ("likely spoofed", "suspicious", "trusted"):
        lines.append(f"| {v.capitalize()} | {verdicts.get(v, 0)} |")
    lines += ["", "| Severity | Alerts |", "|---|---|"]
    for s in ("critical", "high", "medium", "low", "info"):
        lines.append(f"| {s.capitalize()} | {sev.get(s, 0)} |")

    flagged = sorted((a for a in ac.values() if a.alerts), key=lambda a: (a.trust, a.icao24))
    lines += ["", "## Aircraft needing attention", "",
              "| ICAO | Callsign | Trust | Verdict | Findings |", "|---|---|---|---|---|"]
    for a in flagged:
        codes = ", ".join(sorted({x.code for x in a.alerts}))
        lines.append(f"| `{a.icao24}` | {a.callsign or '-'} | {a.trust} | {a.verdict} | {codes} |")

    lines += ["", "## Findings", ""]
    seen_codes = set()
    for a in flagged:
        lines.append(f"### `{a.icao24}` {a.callsign} - trust {a.trust}/100 ({a.verdict})")
        lines.append("")
        for x in sorted(a.alerts, key=lambda x: (-SEVERITY_RANK[x.severity], x.time)):
            lines.append(f"- **{x.severity.upper()} {x.code}** at {utc(x.time)} UTC "
                         f"({x.lat:.3f}, {x.lon:.3f}): {x.message}  ")
            lines.append(f"  ATT&CK for ICS: {ATTACK_TECHNIQUE.get(x.code, '-')}")
            seen_codes.add(x.code)
        lines.append("")

    if seen_codes:
        lines += ["## Recommended response", ""]
        for code in sorted(seen_codes):
            lines.append(f"- **{code}**: {RESPONSE.get(code, '')}")
        lines.append("")

    if evaluation:
        lines += ["## Detection performance (labelled test data)", "",
                  f"Detected **{evaluation['attack_detected']} of {evaluation['attack_total']}** "
                  f"injected attacks ({evaluation['recall']:.0%}). False positives: "
                  f"**{len(evaluation['false_positives'])} of {evaluation['benign_aircraft']}** "
                  f"genuine aircraft ({evaluation['false_positive_rate']:.0%}).", "",
                  "| Attack | Detected | Missed |", "|---|---|---|"]
        for name, row in sorted(evaluation["attacks"].items()):
            lines.append(f"| {name} | {row['detected']}/{row['total']} | "
                         f"{', '.join(row['missed']) or '-'} |")
        lines.append("")

    lines += ["---", "Single-receiver analysis: findings are indicators, not proof. Confirm with "
              "primary radar or MLAT before acting."]
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
