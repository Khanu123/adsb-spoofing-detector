"""Runs every check over a capture and scores each aircraft."""
from dataclasses import dataclass, field

from . import detectors as d
from .models import DEFAULT_RECEIVER, LONDON_AIRPORTS, SEVERITY_RANK

# How much each severity lowers an aircraft's trust score (starts at 100).
PENALTY = {"info": 0, "low": 10, "medium": 25, "high": 55, "critical": 70}

ATTACK_TECHNIQUE = {
    # MITRE ATT&CK for ICS techniques that best describe each finding.
    "GHOST_TRACK": "T0856 Spoof Reporting Message",
    "GHOST_APPEARANCE": "T0856 Spoof Reporting Message",
    "GHOST_DISAPPEARANCE": "T0856 Spoof Reporting Message",
    "GHOST_SWARM": "T0815 Denial of View",
    "POSITION_JUMP": "T0832 Manipulation of View",
    "DUPLICATE_ICAO": "T0856 Spoof Reporting Message",
    "ALTITUDE_JUMP": "T0832 Manipulation of View",
    "BARO_GEO_DIVERGENCE": "T0832 Manipulation of View",
    "BEYOND_RADIO_HORIZON": "T0856 Spoof Reporting Message",
    "VELOCITY_MISMATCH": "T0856 Spoof Reporting Message",
    "HEADING_MISMATCH": "T0856 Spoof Reporting Message",
    "FROZEN_POSITION": "T0856 Spoof Reporting Message",
    "EMERGENCY_SQUAWK": "T0856 Spoof Reporting Message (if not genuine)",
    "INVALID_IDENTITY": "T0856 Spoof Reporting Message",
}


@dataclass
class AircraftSummary:
    icao24: str
    callsign: str
    messages: int
    first_seen: float
    last_seen: float
    trust: int
    verdict: str
    alerts: list = field(default_factory=list)

    @property
    def worst(self):
        return max((a.severity for a in self.alerts), key=SEVERITY_RANK.get, default="none")


@dataclass
class Result:
    alerts: list
    aircraft: dict
    capture_start: float
    capture_end: float
    receiver: object

    def flagged(self, min_severity="medium"):
        rank = SEVERITY_RANK[min_severity]
        return [a for a in self.aircraft.values()
                if any(SEVERITY_RANK[x.severity] >= rank for x in a.alerts)]


def verdict_for(trust):
    if trust >= 80:
        return "trusted"
    if trust >= 50:
        return "suspicious"
    return "likely spoofed"


def analyse(states, receiver=DEFAULT_RECEIVER, airports=LONDON_AIRPORTS):
    """Analyse a list of StateVector messages and return a Result."""
    if not states:
        return Result([], {}, 0, 0, receiver)
    ctx = d.Context(receiver=receiver, airports=airports,
                    capture_start=min(s.time for s in states),
                    capture_end=max(s.time for s in states))
    alerts = []
    ghost_alerts = []
    for points in d.group_by_icao(states).values():
        tracks, labels = d.associate(points)
        dup = d.detect_duplicate_icao(points, tracks, labels)
        alerts += dup
        if not dup:
            alerts += d.detect_position_jumps(points)
            tracks = [points]          # a jump is one aircraft, not two
        alerts += d.detect_emergency_squawk(points)
        alerts += d.detect_invalid_identity(points)
        for tr in tracks:
            if len(tr) < 2:
                continue
            alerts += d.detect_frozen_position(tr)
            alerts += d.detect_velocity_mismatch(tr)
            alerts += d.detect_heading_mismatch(tr)
            alerts += d.detect_altitude_jump(tr)
            alerts += d.detect_baro_geo_divergence(tr)
            alerts += d.detect_beyond_horizon(tr, ctx)
            if dup:
                continue           # duplicates are already explained
            g = d.detect_ghost(tr, ctx)
            ghost_alerts += g
            alerts += g
    alerts += d.detect_swarm(ghost_alerts)
    alerts.sort(key=lambda a: (a.time, a.icao24))

    aircraft = {}
    by_icao = d.group_by_icao(states)
    for icao, pts in by_icao.items():
        mine = [a for a in alerts if a.icao24 == icao]
        trust = max(0, 100 - sum(PENALTY[a.severity] for a in mine))
        callsign = next((p.callsign for p in pts if p.callsign), "")
        aircraft[icao] = AircraftSummary(icao, callsign, len(pts), pts[0].time, pts[-1].time,
                                         trust, verdict_for(trust), mine)
    return Result(alerts, aircraft, ctx.capture_start, ctx.capture_end, receiver)
