"""Loaders for common ADS-B data formats."""
import csv
import json
import math

from .models import StateVector


def _num(value):
    if value is None:
        return None
    value = str(value).strip()
    if value in ("", "None", "null", "nan", "NaN"):
        return None
    try:
        out = float(value)
    except ValueError:
        return None
    return None if math.isnan(out) else out


def _bool(value):
    return str(value).strip().lower() in ("1", "true", "t", "yes")


def load_opensky_csv(path):
    """Load OpenSky Network state vectors (the `state_vectors_data4` CSV layout).

    Rows without a position are skipped, because spoofing checks need one.
    """
    states = []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            lat, lon = _num(row.get("lat")), _num(row.get("lon"))
            t = _num(row.get("time"))
            if lat is None or lon is None or t is None:
                continue
            states.append(StateVector(
                time=t,
                icao24=str(row.get("icao24", "")).strip().lower(),
                lat=lat, lon=lon,
                baroaltitude=_num(row.get("baroaltitude")),
                geoaltitude=_num(row.get("geoaltitude")),
                velocity=_num(row.get("velocity")),
                heading=_num(row.get("heading")),
                vertrate=_num(row.get("vertrate")),
                callsign=str(row.get("callsign", "") or "").strip(),
                onground=_bool(row.get("onground", "false")),
                squawk=str(row.get("squawk", "") or "").strip(),
            ))
    states.sort(key=lambda s: (s.time, s.icao24))
    return states


def load_dump1090_json(paths):
    """Load one or more dump1090 / readsb `aircraft.json` snapshots.

    Units are converted to OpenSky style (metres, m/s) so the detectors see
    the same data whichever receiver software produced it.
    """
    if isinstance(paths, str):
        paths = [paths]
    states = []
    for path in paths:
        with open(path) as fh:
            snap = json.load(fh)
        now = float(snap.get("now", 0))
        for ac in snap.get("aircraft", []):
            if "lat" not in ac or "lon" not in ac:
                continue
            seen = float(ac.get("seen_pos", ac.get("seen", 0)) or 0)
            alt_baro = ac.get("alt_baro", ac.get("altitude"))
            onground = alt_baro == "ground"
            baro_ft = 0.0 if onground else _num(alt_baro)
            geo_ft = _num(ac.get("alt_geom"))
            gs_kt = _num(ac.get("gs", ac.get("speed")))
            vr_fpm = _num(ac.get("baro_rate", ac.get("geom_rate", ac.get("vert_rate"))))
            states.append(StateVector(
                time=now - seen,
                icao24=str(ac.get("hex", "")).strip().lower().lstrip("~"),
                lat=float(ac["lat"]), lon=float(ac["lon"]),
                baroaltitude=None if baro_ft is None else baro_ft * 0.3048,
                geoaltitude=None if geo_ft is None else geo_ft * 0.3048,
                velocity=None if gs_kt is None else gs_kt * 0.514444,
                heading=_num(ac.get("track")),
                vertrate=None if vr_fpm is None else vr_fpm * 0.3048 / 60,
                callsign=str(ac.get("flight", "") or "").strip(),
                onground=onground,
                squawk=str(ac.get("squawk", "") or ""),
            ))
    states.sort(key=lambda s: (s.time, s.icao24))
    return states


FIELDS = ["time", "icao24", "lat", "lon", "velocity", "heading", "vertrate", "callsign",
          "onground", "squawk", "baroaltitude", "geoaltitude"]


def write_opensky_csv(states, path):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(FIELDS)
        for s in states:
            w.writerow([
                f"{s.time:.1f}", s.icao24, f"{s.lat:.6f}", f"{s.lon:.6f}",
                "" if s.velocity is None else f"{s.velocity:.2f}",
                "" if s.heading is None else f"{s.heading:.2f}",
                "" if s.vertrate is None else f"{s.vertrate:.2f}",
                s.callsign, "true" if s.onground else "false", s.squawk,
                "" if s.baroaltitude is None else f"{s.baroaltitude:.1f}",
                "" if s.geoaltitude is None else f"{s.geoaltitude:.1f}",
            ])
