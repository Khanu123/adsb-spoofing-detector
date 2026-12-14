"""Generate a realistic, labelled ADS-B capture over the London area.

Real spoofing captures with ground truth are not publicly available, so this
module flies simple but physically realistic aircraft (turn, climb and speed
limits, receiver line-of-sight, dropped messages) and then injects attacks
whose start and end times are written to a labels file. That lets the
detector be measured with precision and recall instead of guesswork.
"""
import csv
import random

from .geo import destination, haversine_km, bearing_deg, radio_horizon_km, KT_TO_MS, FT_TO_M
from .models import StateVector, DEFAULT_RECEIVER

GATWICK = (51.1481, -0.1903)
HEATHROW = (51.4700, -0.4543)
REDHILL = (51.2136, -0.1386)
SHOREHAM = (50.8356, -0.2972)
START_TIME = 1796220000.0           # 2026-12-02 14:00 UTC
DURATION_S = 40 * 60

AIRLINES = ["BAW", "EZY", "VIR", "RYR", "TUI", "WZZ", "DLH", "AFR", "KLM", "UAE", "NAX", "SHT"]


class Flight:
    """A point-mass aircraft steered by an autopilot through waypoints."""

    def __init__(self, icao, callsign, lat, lon, alt_ft, speed_kt, heading, waypoints,
                 onground=False, land_at=None, rng=None, rotate_kt=150):
        self.icao, self.callsign = icao, callsign
        self.lat, self.lon, self.alt, self.spd, self.hdg = lat, lon, alt_ft, speed_kt, heading
        self.wps = list(waypoints)
        self.onground = onground
        self.land_at = land_at
        self.rotate_kt = rotate_kt
        self.vs = 0.0                      # ft/min
        self.done = False
        self.ground_time = 0.0
        rng = rng or random.Random(0)
        self.geo_offset_m = rng.uniform(-60, 120)   # pressure-dependent baro/GPS gap
        self.squawk = f"{rng.randint(1, 6)}{rng.randint(0, 7)}{rng.randint(0, 7)}{rng.randint(0, 7)}"

    def step(self, dt=1.0):
        if self.done:
            return
        if self.onground and self.land_at is not None and not self.wps:
            self.spd = max(self.spd - 4 * dt, 15)
            self.ground_time += dt
            if self.ground_time > 45:
                self.done = True
        elif self.wps:
            wlat, wlon, walt, wspd = self.wps[0][:4]
            brg = bearing_deg(self.lat, self.lon, wlat, wlon)
            if not self.onground:
                turn = ((brg - self.hdg + 540) % 360) - 180
                self.hdg = (self.hdg + max(-3 * dt, min(3 * dt, turn))) % 360
            accel = 3.0 if self.onground else 1.5
            self.spd += max(-accel * dt, min(accel * dt, wspd - self.spd))
            if self.onground:
                if self.spd >= self.rotate_kt:
                    self.onground = False
            else:
                climb = 2500 if walt > self.alt else -1800
                target_vs = 0.0 if abs(walt - self.alt) < 30 else climb
                self.vs += max(-1500 * dt / 10, min(1500 * dt / 10, target_vs - self.vs))
                self.alt += self.vs * dt / 60
                if (self.vs > 0 and self.alt > walt) or (self.vs < 0 and self.alt < walt):
                    self.alt, self.vs = walt, 0.0
            capture = 0.6 if len(self.wps[0]) > 4 and self.wps[0][4] == "land" else 2.5
            if haversine_km(self.lat, self.lon, wlat, wlon) < capture:
                wp = self.wps.pop(0)
                if len(wp) > 4 and wp[4] == "land":
                    self.onground, self.alt, self.vs = True, wp[2], 0.0
        dist = self.spd * KT_TO_MS * dt / 1000
        self.lat, self.lon = destination(self.lat, self.lon, self.hdg, dist)

    def state(self, t, rng):
        lat, lon = destination(self.lat, self.lon, rng.uniform(0, 360), abs(rng.gauss(0, 0.01)))
        baro = round(self.alt / 25) * 25 * FT_TO_M
        return StateVector(
            time=t, icao24=self.icao, lat=lat, lon=lon, baroaltitude=baro,
            geoaltitude=baro + self.geo_offset_m + rng.gauss(0, 8),
            velocity=self.spd * KT_TO_MS + rng.gauss(0, 0.5), heading=self.hdg % 360,
            vertrate=self.vs * FT_TO_M / 60, callsign=self.callsign, onground=self.onground,
            squawk=self.squawk)


def _icao(rng, used, prefix="4"):
    while True:
        code = prefix + "".join(rng.choice("0123456789abcdef") for _ in range(5))
        if code not in used:
            used.add(code)
            return code


def _callsign(rng):
    return f"{rng.choice(AIRLINES)}{rng.randint(10, 9899)}"[:7]


def _departure(rng, airport, rwy_heading, dest_brg, icao, cs):
    start = destination(*airport, (rwy_heading + 180) % 360, 1.6)
    wps = [(*destination(*airport, rwy_heading, 7), 3000, 220),
           (*destination(*airport, dest_brg, 35), 11000, 290),
           (*destination(*airport, dest_brg, 140), 30000, 430),
           (*destination(*airport, dest_brg, 600), 36000, 460)]
    return Flight(icao, cs, *start, alt_ft=200 if airport == GATWICK else 80, speed_kt=0,
                  heading=rwy_heading, waypoints=wps, onground=True, rng=rng)


def _gatwick_arrival(rng, icao, cs, from_brg, start_km, start_alt, hold=False):
    lat, lon = destination(*GATWICK, from_brg, start_km)
    wps = [(*destination(*GATWICK, from_brg, 70), 11000, 290)]
    if hold:
        fix = destination(*GATWICK, 95, 32)
        for _ in range(2):
            wps += [(*fix, 8000, 220), (*destination(*fix, 95, 10), 8000, 220),
                    (*destination(*destination(*fix, 95, 10), 185, 6), 8000, 220),
                    (*destination(*fix, 185, 6), 8000, 220)]
    wps += [(*destination(*GATWICK, 77, 22), 5000, 210),
            (*destination(*GATWICK, 77, 13), 3500, 170),
            (*destination(*GATWICK, 77, 7), 2300, 150),
            (*destination(*GATWICK, 77, 1.2), 210, 140, "land")]
    hdg = (from_brg + 180) % 360
    return Flight(icao, cs, lat, lon, start_alt, 400 if start_alt > 20000 else 300, hdg, wps,
                  land_at=GATWICK, rng=rng)


def _overflight(rng, icao, cs, rx, entry_brg, start_km):
    lat, lon = destination(rx.lat, rx.lon, entry_brg, start_km)
    exit_brg = (entry_brg + 180 + rng.uniform(-35, 35)) % 360
    end = destination(rx.lat, rx.lon, exit_brg, 700)
    alt = rng.choice([33000, 35000, 37000, 39000])
    return Flight(icao, cs, lat, lon, alt, rng.uniform(430, 490),
                  bearing_deg(lat, lon, *end), [(*end, alt, 470)], rng=rng)


def _receivable(state, rx):
    d = haversine_km(rx.lat, rx.lon, state.lat, state.lon)
    alt = max(state.baroaltitude or 0, 0)
    return d <= min(radio_horizon_km(rx.height_m, alt) * 0.95, rx.max_range_km * 0.9)


def generate(seed=7, receiver=DEFAULT_RECEIVER):
    """Return (states, labels). Labels list dicts with icao24, attack, start, end."""
    rng = random.Random(seed)
    used = set()
    rx = receiver
    flights = []   # (spawn_time, Flight, dropout_window)

    # --- benign traffic --------------------------------------------------
    for _ in range(14):    # overflights already in coverage or entering at the edge
        if rng.random() < 0.5:
            flights.append((0, _overflight(rng, _icao(rng, used), _callsign(rng), rx,
                                           rng.uniform(0, 360), rng.uniform(120, 330)), None))
        else:
            flights.append((rng.uniform(60, DURATION_S - 600),
                            _overflight(rng, _icao(rng, used), _callsign(rng), rx,
                                        rng.uniform(0, 360), 335), None))
    for _ in range(7):     # Gatwick departures (runway 26L)
        flights.append((rng.uniform(0, DURATION_S - 300),
                        _departure(rng, GATWICK, 257, rng.uniform(0, 360),
                                   _icao(rng, used), _callsign(rng)), None))
    for _ in range(7):     # Heathrow departures (runway 27R)
        flights.append((rng.uniform(0, DURATION_S - 300),
                        _departure(rng, HEATHROW, 270, rng.uniform(0, 360),
                                   _icao(rng, used), _callsign(rng)), None))
    for i in range(8):     # Gatwick arrivals, some holding
        if i < 4:
            f = _gatwick_arrival(rng, _icao(rng, used), _callsign(rng), rng.uniform(20, 340),
                                 rng.uniform(80, 150), rng.uniform(14000, 22000), hold=i % 2 == 0)
            flights.append((0, f, None))
        else:
            f = _gatwick_arrival(rng, _icao(rng, used), _callsign(rng), rng.uniform(20, 340),
                                 335, 35000, hold=i == 5)
            flights.append((rng.uniform(60, 900), f, None))
    # two flights with receiver dropouts (a normal, benign gap in coverage)
    for k in (0, 3):
        spawn, f, _ = flights[k]
        flights[k] = (spawn, f, (spawn + 400, spawn + 490))

    labels = []
    states = []

    def fly(spawn, f, dropout=None, emit_filter=None, mutate=None, receivable=True, until=None):
        t, end = spawn, until if until is not None else DURATION_S
        next_emit = spawn
        while t <= end and not f.done:
            f.step(1.0)
            t += 1.0
            if t >= next_emit:
                next_emit = t + rng.uniform(4.0, 6.0)
                if rng.random() < 0.08:
                    continue
                if dropout and dropout[0] <= t <= dropout[1]:
                    continue
                s = f.state(START_TIME + t, rng)
                # Reception depends on where the real transmitter is, so test it
                # before any spoofing changes the reported position or altitude.
                if receivable and not _receivable(s, rx):
                    continue
                if mutate:
                    s = mutate(s, t)
                    if s is None:
                        continue
                states.append(s)

    overflights = [f for sp, f, _ in flights if sp == 0 and f.land_at is None and not f.onground]
    gatwick_deps = [f for sp, f, _ in flights if f.onground and f.land_at is None
                    and haversine_km(f.lat, f.lon, *GATWICK) < 5]
    arrivals = [(sp, f) for sp, f, _ in flights if f.land_at is not None]

    # --- attacks on real aircraft ---------------------------------------
    jump_f = overflights[0]
    jump_window = (900, 960)
    jump_brg = 40

    def jump(s, t):
        if jump_window[0] <= t <= jump_window[1]:
            s.lat, s.lon = destination(s.lat, s.lon, jump_brg, 45)
        return s
    labels.append({"icao24": jump_f.icao, "attack": "position_jump",
                   "start": START_TIME + jump_window[0], "end": START_TIME + jump_window[1]})

    emerg_f = overflights[1]
    emerg_window = (1100, 1400)

    def emergency(s, t):
        if emerg_window[0] <= t <= emerg_window[1]:
            s.squawk = "7700"
        return s
    labels.append({"icao24": emerg_f.icao, "attack": "fake_emergency",
                   "start": START_TIME + emerg_window[0], "end": START_TIME + emerg_window[1]})

    early = [f for sp, f, _ in flights if f in gatwick_deps and sp < DURATION_S - 700]
    alt_f = early[0] if early else gatwick_deps[0]
    alt_spawn = next(sp for sp, f, _ in flights if f is alt_f)
    alt_window = (alt_spawn + 420, alt_spawn + 480)

    def alt_spoof(s, t):
        if alt_window[0] <= t <= alt_window[1]:
            s.baroaltitude -= 3000
        return s
    labels.append({"icao24": alt_f.icao, "attack": "altitude_spoof",
                   "start": START_TIME + alt_window[0], "end": START_TIME + alt_window[1]})

    frozen_spawn, frozen_f = arrivals[1]
    frozen_window = (frozen_spawn + 300, frozen_spawn + 420)
    frozen_pos = {}

    def freeze(s, t):
        if frozen_window[0] <= t <= frozen_window[1]:
            if "p" not in frozen_pos:
                frozen_pos["p"] = (s.lat, s.lon)
            s.lat, s.lon = frozen_pos["p"]
        return s
    labels.append({"icao24": frozen_f.icao, "attack": "frozen_replay",
                   "start": START_TIME + frozen_window[0], "end": START_TIME + frozen_window[1]})

    mutators = {id(jump_f): jump, id(emerg_f): emergency, id(alt_f): alt_spoof,
                id(frozen_f): freeze}
    for spawn, f, dropout in flights:
        fly(spawn, f, dropout, mutate=mutators.get(id(f)))

    # Light aircraft from small airfields: hidden by terrain until ~800 ft,
    # so they genuinely appear and vanish mid-coverage. These are the hard
    # benign cases a single-receiver detector can confuse with ghosts.
    def low_hidden(s, t):
        return None if (s.baroaltitude or 0) < 800 * FT_TO_M else s
    for k in range(2):
        a, b = (REDHILL, SHOREHAM) if k == 0 else (SHOREHAM, REDHILL)
        reg = "G" + "".join(rng.choice("ABCDEFGHJKLMNOPRSTUVWXYZ") for _ in range(4))
        ga = Flight(_icao(rng, used, "4"), reg,
                    *a, 300, 0, bearing_deg(*a, *b),
                    [(*destination(*a, bearing_deg(*a, *b), 6), 2000, 105),
                     (*destination(*b, bearing_deg(*b, *a), 4), 1500, 95),
                     (*b, 300, 70, "land")], onground=True, land_at=b, rng=rng,
                    rotate_kt=60)
        ga.spd = 0
        fly(rng.uniform(300, 1500), ga, mutate=low_hidden)

    # Gradual drift: position walked sideways at 30 m/s, then eased back.
    # Speed and heading stay plausible, so one receiver cannot prove it.
    drift_f = overflights[2] if len(overflights) > 2 else overflights[0]
    drift_window = (1500, 1980)
    drift_states = [s for s in states if s.icao24 == drift_f.icao
                    and drift_window[0] <= s.time - START_TIME <= drift_window[1]]
    for s in drift_states:
        x = s.time - START_TIME - drift_window[0]
        k = 0.03 * min(x, drift_window[1] - drift_window[0] - x)   # out and back, no snap
        s.lat, s.lon = destination(s.lat, s.lon, (s.heading + 90) % 360, k)
    if drift_states:
        labels.append({"icao24": drift_f.icao, "attack": "gradual_drift",
                       "start": START_TIME + drift_window[0], "end": START_TIME + drift_window[1]})

    # --- injected (fake) aircraft ---------------------------------------
    # Duplicate ICAO: impostor copies a real arrival's identity elsewhere.
    dup_spawn, dup_real = arrivals[0]
    dlat, dlon = destination(rx.lat, rx.lon, 320, 70)
    imp = Flight(dup_real.icao, dup_real.callsign, dlat, dlon, 16000, 300, 120,
                 [(*destination(dlat, dlon, 120, 200), 16000, 300)], rng=rng)
    fly(300, imp, until=600)
    labels.append({"icao24": dup_real.icao, "attack": "duplicate_icao",
                   "start": START_TIME + 300, "end": START_TIME + 600})

    # Naive ghost: reports a fixed speed that does not match its movement.
    g = Flight(_icao(rng, used), _callsign(rng), *destination(rx.lat, rx.lon, 30, 35), 9000, 140,
               200, [(*destination(rx.lat, rx.lon, 210, 200), 9000, 140)], rng=rng)

    def naive(s, t):
        s.velocity = 250.0
        s.geoaltitude = None
        return s
    fly(600, g, mutate=naive, until=960)
    labels.append({"icao24": g.icao, "attack": "ghost_naive",
                   "start": START_TIME + 600, "end": START_TIME + 960})

    # Careful ghost: kinematically perfect, only its birth and death give it away.
    g2 = Flight(_icao(rng, used), _callsign(rng), *destination(rx.lat, rx.lon, 280, 50), 12000,
                280, 90, [(*destination(rx.lat, rx.lon, 90, 300), 12000, 280)], rng=rng)
    fly(1200, g2, until=1680)
    labels.append({"icao24": g2.icao, "attack": "ghost_consistent",
                   "start": START_TIME + 1200, "end": START_TIME + 1680})

    # Beyond the radio horizon: low and far away, impossible to receive.
    far = destination(rx.lat, rx.lon, 250, 250)
    g3 = Flight(_icao(rng, used), _callsign(rng), *far, 3000, 180, 60,
                [(*destination(*far, 60, 100), 3000, 180)], rng=rng)
    fly(700, g3, receivable=False, until=1000)
    labels.append({"icao24": g3.icao, "attack": "beyond_horizon",
                   "start": START_TIME + 700, "end": START_TIME + 1000})

    # Ghost swarm: 12 fake aircraft appear together to flood the display.
    centre = destination(rx.lat, rx.lon, 150, 30)
    for _ in range(12):
        lat, lon = destination(*centre, rng.uniform(0, 360), rng.uniform(0, 12))
        hdg = rng.uniform(0, 360)
        sw = Flight(_icao(rng, used), _callsign(rng), lat, lon, rng.uniform(4000, 10000),
                    rng.uniform(180, 260), hdg, [(*destination(lat, lon, hdg, 300), 8000, 220)],
                    rng=rng)
        spawn = 2000 + rng.uniform(0, 40)
        fly(spawn, sw, until=spawn + 180)
        labels.append({"icao24": sw.icao, "attack": "ghost_swarm",
                       "start": START_TIME + spawn, "end": START_TIME + spawn + 180})

    states.sort(key=lambda s: (s.time, s.icao24))
    # Keep only attacks that actually produced messages inside their window.
    seen = {}
    for st in states:
        seen.setdefault(st.icao24, []).append(st.time)
    labels = [lab for lab in labels
              if any(lab["start"] <= t <= lab["end"] for t in seen.get(lab["icao24"], []))]
    return states, labels


def write_labels(labels, path):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["icao24", "attack", "start", "end"])
        w.writeheader()
        for row in labels:
            w.writerow({**row, "start": f"{row['start']:.0f}", "end": f"{row['end']:.0f}"})


def read_labels(path):
    with open(path, newline="") as fh:
        return [{"icao24": r["icao24"], "attack": r["attack"], "start": float(r["start"]),
                 "end": float(r["end"])} for r in csv.DictReader(fh)]
