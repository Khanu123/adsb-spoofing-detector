"""Geodesy helpers: distances, bearings and radio line-of-sight."""
import math

EARTH_RADIUS_KM = 6371.0
KT_TO_MS = 0.514444
FT_TO_M = 0.3048


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance between two points in kilometres."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))


def bearing_deg(lat1, lon1, lat2, lon2):
    """Initial bearing from point 1 to point 2, 0-360 degrees."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def destination(lat, lon, bearing, dist_km):
    """Point reached travelling dist_km from (lat, lon) on a bearing."""
    d = dist_km / EARTH_RADIUS_KM
    b = math.radians(bearing)
    p1, l1 = math.radians(lat), math.radians(lon)
    p2 = math.asin(math.sin(p1) * math.cos(d) + math.cos(p1) * math.sin(d) * math.cos(b))
    l2 = l1 + math.atan2(math.sin(b) * math.sin(d) * math.cos(p1),
                         math.cos(d) - math.sin(p1) * math.sin(p2))
    return math.degrees(p2), (math.degrees(l2) + 540) % 360 - 180


def angle_diff(a, b):
    """Smallest absolute difference between two headings in degrees."""
    d = abs(a - b) % 360
    return 360 - d if d > 180 else d


def radio_horizon_km(receiver_height_m, target_height_m):
    """Line-of-sight range for VHF/UHF with standard 4/3 Earth refraction.

    ADS-B on 1090 MHz is line-of-sight, so an aircraft further away than this
    cannot physically be heard by the receiver.
    """
    return 4.12 * (math.sqrt(max(receiver_height_m, 0)) + math.sqrt(max(target_height_m, 0)))
