"""Data structures shared across the package."""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class StateVector:
    """One ADS-B position report, using OpenSky Network field names and units.

    time: unix seconds; lat/lon: degrees; baroaltitude/geoaltitude: metres;
    velocity: ground speed in m/s; heading: degrees true; vertrate: m/s.
    """
    time: float
    icao24: str
    lat: float
    lon: float
    baroaltitude: Optional[float]
    geoaltitude: Optional[float] = None
    velocity: Optional[float] = None
    heading: Optional[float] = None
    vertrate: Optional[float] = None
    callsign: str = ""
    onground: bool = False
    squawk: str = ""


@dataclass
class Receiver:
    """The ground station that heard the messages."""
    lat: float
    lon: float
    height_m: float = 15.0          # antenna height above ground
    max_range_km: float = 450.0     # practical limit of the receiver


@dataclass
class Airport:
    code: str
    lat: float
    lon: float
    radius_km: float = 25.0         # tracks may start/end inside this radius


@dataclass
class Alert:
    code: str
    severity: str                   # info, low, medium, high, critical
    icao24: str
    time: float
    lat: float
    lon: float
    message: str
    evidence: dict = field(default_factory=dict)
    callsign: str = ""

    def to_dict(self):
        return {
            "code": self.code, "severity": self.severity, "icao24": self.icao24,
            "callsign": self.callsign, "time": self.time, "lat": round(self.lat, 5),
            "lon": round(self.lon, 5), "message": self.message, "evidence": self.evidence,
        }


SEVERITY_RANK = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}

# London area airports used to decide whether a track can legitimately
# start or end mid-coverage (take-offs and landings).
LONDON_AIRPORTS = [
    Airport("EGKK", 51.1481, -0.1903),   # Gatwick
    Airport("EGLL", 51.4700, -0.4543),   # Heathrow
    Airport("EGLC", 51.5053, 0.0553),    # London City
    Airport("EGSS", 51.8850, 0.2350),    # Stansted
    Airport("EGGW", 51.8747, -0.3683),   # Luton
    Airport("EGKB", 51.3308, 0.0325),    # Biggin Hill
    Airport("EGHI", 50.9503, -1.3568),   # Southampton
    Airport("EGMD", 50.9561, 0.9392),    # Lydd
]

# Default receiver: a rooftop antenna in Crawley, West Sussex.
DEFAULT_RECEIVER = Receiver(lat=51.1150, lon=-0.1870, height_m=15.0)
