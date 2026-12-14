import pytest

from adsbguard.geo import haversine_km, bearing_deg, destination, angle_diff, radio_horizon_km


def test_gatwick_to_heathrow_distance():
    # Published straight-line distance is about 40 km.
    assert haversine_km(51.1481, -0.1903, 51.4700, -0.4543) == pytest.approx(40.3, abs=0.5)


def test_destination_round_trip():
    lat, lon = destination(51.0, 0.0, 77.0, 100.0)
    assert haversine_km(51.0, 0.0, lat, lon) == pytest.approx(100.0, abs=0.01)
    assert bearing_deg(51.0, 0.0, lat, lon) == pytest.approx(77.0, abs=0.1)


def test_angle_diff_wraps_round_north():
    assert angle_diff(350, 10) == 20
    assert angle_diff(10, 350) == 20
    assert angle_diff(90, 270) == 180


def test_radio_horizon_grows_with_altitude():
    low = radio_horizon_km(15, 300)
    high = radio_horizon_km(15, 11000)
    assert low < 100
    assert 400 < high < 460
