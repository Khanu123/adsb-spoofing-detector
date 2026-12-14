import json
import os

from adsbguard import io, simulate
from adsbguard.cli import main
from adsbguard.engine import analyse
from adsbguard.evaluate import evaluate
from adsbguard.models import LONDON_AIRPORTS, Airport

HERE = os.path.dirname(__file__)


def test_simulation_is_reproducible():
    a, la = simulate.generate(3)
    b, lb = simulate.generate(3)
    assert len(a) == len(b) and la == lb
    assert a[100].lat == b[100].lat


def test_detector_quality_on_simulated_captures():
    """Guard rails: CI fails if a change makes detection noticeably worse."""
    detected = total = fps = benign = 0
    for seed in range(1, 6):
        states, labels = simulate.generate(seed)
        ev = evaluate(analyse(states), labels)
        detected += ev["attack_detected"]
        total += ev["attack_total"]
        fps += len(ev["false_positives"])
        benign += ev["benign_aircraft"]
        for name, row in ev["attacks"].items():
            if name != "gradual_drift":          # known single-receiver blind spot
                assert row["detected"] == row["total"], (seed, name, row)
    assert detected / total >= 0.9
    assert fps / benign <= 0.05


def test_local_airfields_remove_light_aircraft_false_positives():
    airports = LONDON_AIRPORTS + [Airport("EGKR", 51.2136, -0.1386, 10),
                                  Airport("EGKA", 50.8356, -0.2972, 10)]
    states, labels = simulate.generate(7)
    ev = evaluate(analyse(states, airports=airports), labels)
    assert ev["false_positives"] == []


def test_csv_round_trip(tmp_path):
    states, _ = simulate.generate(2)
    path = tmp_path / "cap.csv"
    io.write_opensky_csv(states[:500], path)
    back = io.load_opensky_csv(path)
    assert len(back) == 500
    assert abs(back[0].lat - states[0].lat) < 1e-5


def test_dump1090_loader():
    states = io.load_dump1090_json(os.path.join(HERE, "fixtures", "aircraft.json"))
    assert len(states) == 2                       # the entry without a position is skipped
    s = next(x for x in states if x.icao24 == "406b3c")
    assert abs(s.baroaltitude - 35000 * 0.3048) < 0.01
    assert abs(s.velocity - 450 * 0.514444) < 0.01
    assert any(x.onground for x in states)


def test_cli_writes_reports(tmp_path):
    cap, lab = tmp_path / "c.csv", tmp_path / "l.csv"
    assert main(["simulate", "--seed", "4", "--out", str(cap), "--labels", str(lab)]) == 0
    out = tmp_path / "out"
    assert main(["analyse", str(cap), "--labels", str(lab), "--out", str(out), "--no-map"]) == 0
    report = json.loads((out / "report.json").read_text())
    assert report["alerts"] and report["aircraft"]
    assert "Detection performance" in (out / "report.md").read_text()
