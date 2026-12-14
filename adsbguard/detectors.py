"""Spoofing and integrity checks for ADS-B tracks.

ADS-B has no authentication: anyone with a cheap software-defined radio can
transmit position reports. These checks look for things a real aircraft
cannot do, or that a receiver could not physically hear.
"""
import re
import statistics
from collections import defaultdict
from dataclasses import dataclass

from .geo import haversine_km, bearing_deg, angle_diff, radio_horizon_km
from .models import Alert

FT_PER_M = 3.28084
KT_PER_MS = 1.943844

# Thresholds. Civil aircraft rarely exceed ~650 kt ground speed even with
# a strong jet stream, so 750 kt gives a safe margin.
MAX_GROUND_SPEED_MS = 750 / KT_PER_MS
ASSOCIATION_SPEED_MS = 700 / KT_PER_MS
ASSOCIATION_TOLERANCE_KM = 5.0
MAX_VERTICAL_RATE_MS = 8000 / FT_PER_M / 60        # 8,000 ft/min
EMERGENCY_SQUAWKS = {"7500": "unlawful interference (hijack)",
                     "7600": "radio failure",
                     "7700": "general emergency"}
CALLSIGN_RE = re.compile(r"^[A-Z0-9]{2,8}$")
ICAO_RE = re.compile(r"^[0-9a-f]{6}$")


@dataclass
class Context:
    receiver: object
    airports: list
    capture_start: float
    capture_end: float
    edge_margin_s: float = 120.0


def _alert(code, severity, s, message, **evidence):
    return Alert(code=code, severity=severity, icao24=s.icao24, time=s.time, lat=s.lat,
                 lon=s.lon, message=message, evidence=evidence, callsign=s.callsign)


def _alt(s):
    return s.baroaltitude if s.baroaltitude is not None else (s.geoaltitude or 0.0)


def _dist(a, b):
    return haversine_km(a.lat, a.lon, b.lat, b.lon)


def group_by_icao(states):
    groups = defaultdict(list)
    for s in states:
        groups[s.icao24].append(s)
    for pts in groups.values():
        pts.sort(key=lambda s: s.time)
    return groups


def associate(points):
    """Split one ICAO address's messages into physically consistent tracks.

    Each message joins the nearest existing track it could have reached at
    up to 700 kt; otherwise it starts a new track. Returns (tracks, labels)
    where labels[i] is the track index of points[i].
    """
    tracks, labels = [], []
    for p in points:
        best, best_d = None, None
        for i, tr in enumerate(tracks):
            last = tr[-1]
            dt = max(p.time - last.time, 0.0)
            d = _dist(last, p)
            if d <= ASSOCIATION_SPEED_MS * dt / 1000 + ASSOCIATION_TOLERANCE_KM:
                if best_d is None or d < best_d:
                    best, best_d = i, d
        if best is None:
            tracks.append([p])
            labels.append(len(tracks) - 1)
        else:
            tracks[best].append(p)
            labels.append(best)
    return tracks, labels


def detect_duplicate_icao(points, tracks, labels):
    """Two aircraft transmitting the same ICAO address at the same time.

    Real aircraft have a unique 24-bit address, so interleaved messages from
    two far-apart places mean one of them is an impostor.
    """
    if len(tracks) < 2:
        return []
    switches = sum(1 for a, b in zip(labels, labels[1:]) if a != b)
    sizes = sorted((len(t) for t in tracks), reverse=True)
    if switches >= 4 and sizes[1] >= 3:
        a, b = tracks[0], max(tracks[1:], key=len)
        sep = _dist(a[len(a) // 2], b[len(b) // 2])
        return [_alert("DUPLICATE_ICAO", "high", b[0],
                       f"ICAO {points[0].icao24} transmitting from two places at once "
                       f"(~{sep:.0f} km apart, {switches} interleaved switches)",
                       tracks=len(tracks), switches=switches, separation_km=round(sep, 1))]
    return []


def detect_position_jumps(points):
    """A position that moves faster than any civil aircraft can fly."""
    alerts = []
    for a, b in zip(points, points[1:]):
        dt = b.time - a.time
        if dt <= 0:
            continue
        d = _dist(a, b)
        speed = d * 1000 / dt
        if d > 3.0 and speed > MAX_GROUND_SPEED_MS:
            alerts.append(_alert("POSITION_JUMP", "high", b,
                                 f"Position jumped {d:.1f} km in {dt:.0f} s "
                                 f"(implied {speed * KT_PER_MS:,.0f} kt)",
                                 jump_km=round(d, 1), seconds=round(dt, 1),
                                 implied_speed_kt=round(speed * KT_PER_MS)))
    return alerts


def _pairs(track, min_dt=2.0, max_dt=60.0):
    for a, b in zip(track, track[1:]):
        dt = b.time - a.time
        if min_dt <= dt <= max_dt and not a.onground and not b.onground:
            yield a, b, dt


def detect_frozen_position(track, run=4):
    """Messages keep arriving with a high reported speed but the aircraft
    does not move: typical of a replayed or frozen spoofed track."""
    streak, start = 0, None
    for a, b, _dt in _pairs(track):
        moving = (b.velocity or 0) > 50
        if moving and _dist(a, b) < 0.05:
            streak += 1
            start = start or b
            if streak == run:
                return [_alert("FROZEN_POSITION", "high", start,
                               f"Reported {b.velocity * KT_PER_MS:.0f} kt but position frozen "
                               f"for {run} consecutive messages",
                               reported_speed_kt=round(b.velocity * KT_PER_MS))]
        else:
            streak, start = 0, None
    return []


def _baselines(track, min_span=20.0, max_span=90.0):
    """Pairs of messages 20-90 s apart, so small position noise and short
    message gaps do not swamp the comparison."""
    j = 0
    for i, a in enumerate(track):
        j = max(j, i + 1)
        while j < len(track) and track[j].time - a.time < min_span:
            j += 1
        if j >= len(track):
            return
        b = track[j]
        span = b.time - a.time
        if span <= max_span and not a.onground and not b.onground:
            yield a, b, span


def detect_velocity_mismatch(track, run=4, tolerance=0.35):
    """Reported ground speed disagrees with how far the aircraft actually moved."""
    streak, first = 0, None
    for a, b, dt in _baselines(track):
        d = _dist(a, b)
        speeds = [s.velocity for s in track if a.time <= s.time <= b.time and s.velocity]
        if not speeds or min(speeds) < 50:
            streak, first = 0, None
            continue
        reported = statistics.median(speeds)
        implied = d * 1000 / dt
        if abs(reported - implied) / max(reported, implied) > tolerance:
            streak += 1
            first = first or (b, reported, implied)
            if streak == run:
                s, rep, imp = first
                return [_alert("VELOCITY_MISMATCH", "medium", s,
                               f"Reports {rep * KT_PER_MS:.0f} kt but moves at "
                               f"{imp * KT_PER_MS:.0f} kt",
                               reported_kt=round(rep * KT_PER_MS),
                               implied_kt=round(imp * KT_PER_MS))]
        else:
            streak, first = 0, None
    return []


def detect_heading_mismatch(track, run=4, tolerance=40.0):
    """Reported track angle disagrees with the direction of movement."""
    streak, first = 0, None
    for a, b, _dt in _pairs(track):
        if _dist(a, b) < 0.3 or b.heading is None or a.heading is None:
            streak, first = 0, None
            continue
        if angle_diff(a.heading, b.heading) > 20:      # turning: chord lags heading
            streak, first = 0, None
            continue
        actual = bearing_deg(a.lat, a.lon, b.lat, b.lon)
        diff = angle_diff(actual, b.heading)
        if diff > tolerance:
            streak += 1
            first = first or (b, actual, diff)
            if streak == run:
                s, act, dif = first
                return [_alert("HEADING_MISMATCH", "medium", s,
                               f"Reports heading {s.heading:.0f} deg but travels {act:.0f} deg",
                               reported_deg=round(s.heading), actual_deg=round(act),
                               difference_deg=round(dif))]
        else:
            streak, first = 0, None
    return []


def detect_altitude_jump(track):
    """Barometric altitude changes faster than an airliner can climb or dive."""
    for a, b, dt in _pairs(track, min_dt=3.0):
        if a.baroaltitude is None or b.baroaltitude is None:
            continue
        rate = (b.baroaltitude - a.baroaltitude) / dt
        if abs(rate) > MAX_VERTICAL_RATE_MS:
            return [_alert("ALTITUDE_JUMP", "high", b,
                           f"Altitude changed {(b.baroaltitude - a.baroaltitude) * FT_PER_M:+,.0f} ft "
                           f"in {dt:.0f} s ({rate * FT_PER_M * 60:+,.0f} ft/min)",
                           change_ft=round((b.baroaltitude - a.baroaltitude) * FT_PER_M),
                           rate_fpm=round(rate * FT_PER_M * 60))]
    return []


def detect_baro_geo_divergence(track, limit_m=300.0, run=3):
    """Barometric and GPS altitude drift apart. The gap between them depends
    on air pressure, so each track is compared with its own typical gap."""
    gaps = [(s, s.geoaltitude - s.baroaltitude) for s in track
            if s.geoaltitude is not None and s.baroaltitude is not None and not s.onground]
    if len(gaps) < 6:
        return []
    typical = statistics.median(g for _, g in gaps)
    streak = 0
    for s, g in gaps:
        if abs(g - typical) > limit_m:
            streak += 1
            if streak == run:
                return [_alert("BARO_GEO_DIVERGENCE", "medium", s,
                               f"GPS and barometric altitude disagree by "
                               f"{abs(g - typical) * FT_PER_M:,.0f} ft more than usual",
                               deviation_ft=round(abs(g - typical) * FT_PER_M))]
        else:
            streak = 0
    return []


def detect_beyond_horizon(track, ctx):
    """Position is further away than the receiver could physically hear.
    1090 MHz is line-of-sight, so low and far away is impossible."""
    r = ctx.receiver
    for s in track:
        d = haversine_km(r.lat, r.lon, s.lat, s.lon)
        horizon = radio_horizon_km(r.height_m, max(_alt(s), 0))
        limit = min(horizon * 1.15, r.max_range_km)
        if d > limit:
            return [_alert("BEYOND_RADIO_HORIZON", "high", s,
                           f"Received from {d:.0f} km at {_alt(s) * FT_PER_M:,.0f} ft, but "
                           f"line-of-sight limit is {horizon:.0f} km",
                           distance_km=round(d), horizon_km=round(horizon),
                           altitude_ft=round(_alt(s) * FT_PER_M))]
    return []


AIRPORT_LOW_ALT_FT = 3000


def _near_airport(s, ctx):
    """Close to an airport and low enough to be taking off or landing.

    Low aircraft near airports are often hidden by buildings and terrain, so
    they may legitimately pop up or drop out of view. A high aircraft near an
    airport gets no such excuse."""
    if _alt(s) * FT_PER_M > AIRPORT_LOW_ALT_FT:
        return False
    return any(haversine_km(s.lat, s.lon, ap.lat, ap.lon) <= ap.radius_km for ap in ctx.airports)


def _mid_coverage(s, ctx):
    r = ctx.receiver
    d = haversine_km(r.lat, r.lon, s.lat, s.lon)
    horizon = radio_horizon_km(r.height_m, max(_alt(s), 0))
    return d < 0.5 * min(horizon, r.max_range_km)


def detect_ghost(track, ctx):
    """Real aircraft enter coverage at its edge or take off from an airport.
    A track that pops into existence (or vanishes) airborne in the middle of
    good coverage, away from any airport, is suspicious."""
    first, last = track[0], track[-1]
    appeared = (first.time - ctx.capture_start > ctx.edge_margin_s and not first.onground
                and _mid_coverage(first, ctx) and not _near_airport(first, ctx))
    vanished = (ctx.capture_end - last.time > ctx.edge_margin_s and not last.onground
                and _mid_coverage(last, ctx) and not _near_airport(last, ctx))
    r = ctx.receiver
    d = haversine_km(r.lat, r.lon, first.lat, first.lon)
    if appeared and vanished:
        life = (last.time - first.time) / 60
        return [_alert("GHOST_TRACK", "high", first,
                       f"Track appeared and vanished mid-coverage ({d:.0f} km from receiver) "
                       f"after {life:.1f} min, away from any airport",
                       distance_km=round(d), lifetime_min=round(life, 1))]
    if appeared:
        return [_alert("GHOST_APPEARANCE", "medium", first,
                       f"Track appeared airborne {d:.0f} km from the receiver, inside "
                       f"coverage and away from any airport",
                       distance_km=round(d), altitude_ft=round(_alt(first) * FT_PER_M))]
    if vanished:
        dl = haversine_km(r.lat, r.lon, last.lat, last.lon)
        return [_alert("GHOST_DISAPPEARANCE", "low", last,
                       f"Track vanished airborne {dl:.0f} km from the receiver, inside coverage",
                       distance_km=round(dl))]
    return []


def detect_swarm(ghost_alerts, window_s=60.0, radius_km=30.0, minimum=5):
    """Many ghost tracks appearing together: an attempt to flood a
    controller's display (denial of view)."""
    starts = sorted((a for a in ghost_alerts if a.code in ("GHOST_TRACK", "GHOST_APPEARANCE")),
                    key=lambda a: a.time)
    alerts, used = [], set()
    for i, a in enumerate(starts):
        if a.icao24 in used:
            continue
        group = [b for b in starts[i:] if b.time - a.time <= window_s
                 and haversine_km(a.lat, a.lon, b.lat, b.lon) <= radius_km]
        if len(group) >= minimum:
            members = sorted({g.icao24 for g in group})
            used.update(members)
            for g in group:
                alerts.append(Alert("GHOST_SWARM", "critical", g.icao24, g.time, g.lat, g.lon,
                                    f"One of {len(members)} new tracks that appeared within "
                                    f"{window_s:.0f} s in a {radius_km:.0f} km area",
                                    {"swarm_size": len(members), "members": members[:20]},
                                    g.callsign))
    return alerts


def detect_emergency_squawk(points):
    """Emergency codes are not spoofing on their own, but a fake 7500 or
    7700 is a classic way to cause disruption, so they are always raised
    for verification."""
    for s in points:
        if s.squawk in EMERGENCY_SQUAWKS:
            return [_alert("EMERGENCY_SQUAWK", "info", s,
                           f"Squawking {s.squawk} ({EMERGENCY_SQUAWKS[s.squawk]}): "
                           f"verify with ATC before acting", squawk=s.squawk)]
    return []


def detect_invalid_identity(points):
    s = points[0]
    problems = []
    if not ICAO_RE.match(s.icao24) or s.icao24 in ("000000", "ffffff"):
        problems.append(f"invalid ICAO address '{s.icao24}'")
    callsigns = {p.callsign for p in points if p.callsign}
    bad = [c for c in callsigns if not CALLSIGN_RE.match(c)]
    if bad:
        problems.append(f"malformed callsign {bad[0]!r}")
    if len(callsigns) > 2:
        problems.append(f"{len(callsigns)} different callsigns")
    if problems:
        return [_alert("INVALID_IDENTITY", "low", s, "; ".join(problems).capitalize())]
    return []
