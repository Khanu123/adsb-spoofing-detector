"""Build small hand-made tracks for unit tests."""
from adsbguard.geo import destination
from adsbguard.models import StateVector, Receiver
from adsbguard.detectors import Context
from adsbguard.models import LONDON_AIRPORTS

RX = Receiver(51.115, -0.187, 15.0)
T0 = 1_800_000_000.0


def track(icao="4ca123", start=(51.30, -0.60), heading=90.0, speed_ms=230.0, alt_m=10000.0,
          n=30, dt=5.0, t0=T0, callsign="BAW123", squawk="2341"):
    pts, (lat, lon) = [], start
    for i in range(n):
        pts.append(StateVector(time=t0 + i * dt, icao24=icao, lat=lat, lon=lon,
                               baroaltitude=alt_m, geoaltitude=alt_m + 50, velocity=speed_ms,
                               heading=heading, vertrate=0.0, callsign=callsign, squawk=squawk))
        lat, lon = destination(lat, lon, heading, speed_ms * dt / 1000)
    return pts


def ctx(start=T0 - 3600, end=T0 + 3600, receiver=RX):
    return Context(receiver=receiver, airports=LONDON_AIRPORTS, capture_start=start,
                   capture_end=end)
