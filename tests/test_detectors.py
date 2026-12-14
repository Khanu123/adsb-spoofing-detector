import copy

from adsbguard import detectors as d
from adsbguard.engine import analyse
from adsbguard.geo import destination
from tests.helpers import track, ctx, RX, T0


def codes(alerts):
    return {a.code for a in alerts}


def test_clean_track_raises_nothing():
    t = track()
    assert d.detect_position_jumps(t) == []
    assert d.detect_velocity_mismatch(t) == []
    assert d.detect_heading_mismatch(t) == []
    assert d.detect_altitude_jump(t) == []
    assert d.detect_baro_geo_divergence(t) == []
    assert d.detect_beyond_horizon(t, ctx()) == []
    assert d.detect_frozen_position(t) == []


def test_position_jump():
    t = track()
    t[10].lat, t[10].lon = destination(t[10].lat, t[10].lon, 0, 40)
    alerts = d.detect_position_jumps(t)
    assert alerts and alerts[0].code == "POSITION_JUMP"
    assert alerts[0].evidence["implied_speed_kt"] > 750


def test_fast_but_possible_aircraft_is_not_a_jump():
    t = track(speed_ms=330)          # ~640 kt with a strong jet stream
    assert d.detect_position_jumps(t) == []


def test_velocity_mismatch():
    t = track(speed_ms=120)
    for s in t:
        s.velocity = 250.0
    assert codes(d.detect_velocity_mismatch(t)) == {"VELOCITY_MISMATCH"}


def test_heading_mismatch():
    t = track(heading=90)
    for s in t:
        s.heading = 180.0
    assert codes(d.detect_heading_mismatch(t)) == {"HEADING_MISMATCH"}


def test_altitude_jump_and_divergence():
    t = track()
    for s in t[12:18]:
        s.baroaltitude -= 3000
    assert codes(d.detect_altitude_jump(t)) == {"ALTITUDE_JUMP"}
    assert codes(d.detect_baro_geo_divergence(t)) == {"BARO_GEO_DIVERGENCE"}


def test_frozen_position():
    t = track()
    for s in t[10:16]:
        s.lat, s.lon = t[10].lat, t[10].lon
    assert codes(d.detect_frozen_position(t)) == {"FROZEN_POSITION"}


def test_beyond_radio_horizon():
    far = destination(RX.lat, RX.lon, 250, 250)
    t = track(start=far, alt_m=900)          # 3,000 ft at 250 km cannot be heard
    assert codes(d.detect_beyond_horizon(t, ctx())) == {"BEYOND_RADIO_HORIZON"}


def test_high_and_far_is_fine():
    far = destination(RX.lat, RX.lon, 250, 250)
    t = track(start=far, alt_m=11000)        # FL360 at 250 km is normal
    assert d.detect_beyond_horizon(t, ctx()) == []


def test_ghost_track_mid_coverage():
    start = destination(RX.lat, RX.lon, 300, 50)
    t = track(start=start, alt_m=3600, n=40)
    assert codes(d.detect_ghost(t, ctx())) == {"GHOST_TRACK"}


def test_track_at_capture_start_is_not_a_ghost():
    start = destination(RX.lat, RX.lon, 300, 50)
    t = track(start=start, alt_m=3600, n=40)
    c = ctx(start=T0, end=t[-1].time)       # aircraft was already there when recording began
    assert d.detect_ghost(t, c) == []


def test_low_departure_near_airport_is_not_a_ghost():
    t = track(start=(51.47, -0.43), alt_m=600, n=40)   # just off Heathrow at 2,000 ft
    alerts = d.detect_ghost(t, ctx())
    assert "GHOST_APPEARANCE" not in codes(alerts) and "GHOST_TRACK" not in codes(alerts)


def test_high_track_near_airport_is_still_a_ghost():
    t = track(start=(51.47, -0.43), alt_m=3000, n=40)  # 10,000 ft over Heathrow, from nowhere
    assert codes(d.detect_ghost(t, ctx())) & {"GHOST_APPEARANCE", "GHOST_TRACK"}


def test_duplicate_icao_interleaved():
    a = track(icao="400abc", start=(51.3, -0.6), n=30)
    b = track(icao="400abc", start=(51.6, 0.3), heading=200, n=30, t0=T0 + 2.5)
    pts = sorted(a + b, key=lambda s: s.time)
    tracks, labels = d.associate(pts)
    assert len(tracks) == 2
    assert codes(d.detect_duplicate_icao(pts, tracks, labels)) == {"DUPLICATE_ICAO"}


def test_swarm():
    alerts = []
    for i in range(6):
        s = track(icao=f"40000{i}", start=destination(51.0, 0.0, i * 60, 5), n=2)[0]
        alerts += [d._alert("GHOST_TRACK", "high", s, "x")]
    assert codes(d.detect_swarm(alerts)) == {"GHOST_SWARM"}
    assert d.detect_swarm(alerts[:3]) == []


def test_emergency_and_identity():
    t = track(squawk="7700")
    assert codes(d.detect_emergency_squawk(t)) == {"EMERGENCY_SQUAWK"}
    bad = track(icao="zzzzzz", callsign="bad call!")
    assert codes(d.detect_invalid_identity(bad)) == {"INVALID_IDENTITY"}


def test_engine_scores_and_verdicts():
    good = track(icao="400001")
    spoofed = track(icao="400002", start=(51.0, -0.9))
    spoofed = copy.deepcopy(spoofed)
    spoofed[10].lat, spoofed[10].lon = destination(spoofed[10].lat, spoofed[10].lon, 0, 50)
    result = analyse(good + spoofed, receiver=RX)
    assert result.aircraft["400001"].verdict == "trusted"
    assert result.aircraft["400002"].verdict == "likely spoofed"
