"""Command line interface.

    python -m adsbguard analyse data/sample_capture.csv --labels data/sample_labels.csv
    python -m adsbguard analyse aircraft_*.json --format dump1090
    python -m adsbguard simulate --seed 7
    python -m adsbguard benchmark --runs 20
"""
import argparse
import csv
import glob
import os
import sys

from . import io, simulate
from .engine import analyse
from .evaluate import evaluate
from .models import Airport, LONDON_AIRPORTS, Receiver, DEFAULT_RECEIVER
from .report import to_json, to_markdown


def _airports(extra_path):
    airports = list(LONDON_AIRPORTS)
    if extra_path:
        with open(extra_path, newline="") as fh:
            for row in csv.DictReader(fh):
                airports.append(Airport(row["code"], float(row["lat"]), float(row["lon"]),
                                        float(row.get("radius_km") or 15)))
    return airports


def cmd_analyse(args):
    files = []
    for pattern in args.input:
        files += sorted(glob.glob(pattern)) or [pattern]
    if args.format == "dump1090":
        states = io.load_dump1090_json(files)
    else:
        states = []
        for f in files:
            states += io.load_opensky_csv(f)
    receiver = Receiver(args.rx_lat, args.rx_lon, args.rx_height) if args.rx_lat is not None \
        else DEFAULT_RECEIVER
    airports = _airports(args.airfields)
    result = analyse(states, receiver, airports)
    ev = evaluate(result, simulate.read_labels(args.labels)) if args.labels else None

    os.makedirs(args.out, exist_ok=True)
    to_markdown(result, os.path.join(args.out, "report.md"), ev)
    to_json(result, os.path.join(args.out, "report.json"))
    if not args.no_map:
        from .plot import draw_map
        draw_map(result, states, os.path.join(args.out, "map.png"), airports, extent_km=300,
                 title="Overview: genuine traffic (grey) vs findings (colour)")
        draw_map(result, states, os.path.join(args.out, "map_london.png"), airports, extent_km=90,
                 title="London area close-up")

    print(f"{len(states):,} messages from {len(result.aircraft)} aircraft")
    for a in sorted(result.aircraft.values(), key=lambda a: a.trust):
        if a.alerts and a.verdict != "trusted":
            codes = ", ".join(sorted({x.code for x in a.alerts}))
            print(f"  {a.icao24}  {a.callsign:<8} trust {a.trust:>3}  {a.verdict:<15} {codes}")
    if ev:
        print(f"Detected {ev['attack_detected']}/{ev['attack_total']} attacks, "
              f"{len(ev['false_positives'])}/{ev['benign_aircraft']} false positives")
    print(f"Report written to {args.out}/")
    return 0


def cmd_simulate(args):
    states, labels = simulate.generate(args.seed)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    io.write_opensky_csv(states, args.out)
    simulate.write_labels(labels, args.labels)
    print(f"Wrote {len(states):,} messages to {args.out} and {len(labels)} labels to {args.labels}")
    return 0


def cmd_benchmark(args):
    totals, fps, benign = {}, 0, 0
    airports = _airports(args.airfields)
    for seed in range(1, args.runs + 1):
        states, labels = simulate.generate(seed)
        ev = evaluate(analyse(states, DEFAULT_RECEIVER, airports), labels)
        for name, row in ev["attacks"].items():
            t = totals.setdefault(name, [0, 0])
            t[0] += row["detected"]
            t[1] += row["total"]
        fps += len(ev["false_positives"])
        benign += ev["benign_aircraft"]
    det = sum(v[0] for v in totals.values())
    tot = sum(v[1] for v in totals.values())
    print(f"{args.runs} simulated captures")
    print(f"{'Attack':<18}{'Detected':>12}")
    for name in sorted(totals):
        d, t = totals[name]
        print(f"{name:<18}{d:>5}/{t:<5} {d / t:>5.0%}")
    print(f"{'ALL ATTACKS':<18}{det:>5}/{tot:<5} {det / tot:>5.0%}")
    print(f"False positives: {fps}/{benign} genuine aircraft ({fps / benign:.1%})")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="adsbguard", description="Detect spoofed ADS-B traffic.")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("analyse", help="analyse a capture")
    a.add_argument("input", nargs="+", help="CSV/JSON file(s) or glob patterns")
    a.add_argument("--format", choices=["opensky", "dump1090"], default="opensky")
    a.add_argument("--labels", help="ground-truth labels CSV to score against")
    a.add_argument("--airfields", help="extra airfields CSV (code,lat,lon,radius_km)")
    a.add_argument("--rx-lat", type=float)
    a.add_argument("--rx-lon", type=float)
    a.add_argument("--rx-height", type=float, default=15.0)
    a.add_argument("--out", default="reports")
    a.add_argument("--no-map", action="store_true")
    a.set_defaults(func=cmd_analyse)

    s = sub.add_parser("simulate", help="generate a labelled test capture")
    s.add_argument("--seed", type=int, default=7)
    s.add_argument("--out", default="data/sample_capture.csv")
    s.add_argument("--labels", default="data/sample_labels.csv")
    s.set_defaults(func=cmd_simulate)

    b = sub.add_parser("benchmark", help="score the detector over many simulated captures")
    b.add_argument("--runs", type=int, default=20)
    b.add_argument("--airfields", help="extra airfields CSV")
    b.set_defaults(func=cmd_benchmark)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
