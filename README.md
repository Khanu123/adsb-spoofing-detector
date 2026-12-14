# ADS-B Spoofing Detector

[![CI](https://github.com/Khanu123/adsb-spoofing-detector/actions/workflows/ci.yml/badge.svg)](https://github.com/Khanu123/adsb-spoofing-detector/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Detects fake and manipulated aircraft position reports (ADS-B) using a single ground receiver.
It flags ghost aircraft, teleporting planes, cloned identities, altitude tampering, replayed
tracks and signals that are physically impossible to receive. Each aircraft gets a trust score,
and the tool writes an analyst-ready incident report with MITRE ATT&CK for ICS mapping.

![London area close-up](docs/map_london.png)

## Why this matters

ADS-B is how aircraft broadcast their identity, position, altitude and speed on 1090 MHz.
Air traffic control, collision avoidance and flight-tracking sites all rely on it. It has
**no authentication or encryption**: anyone can receive it, and anyone with a cheap
software-defined radio could transmit fake messages. Researchers showed fake "ghost" aircraft
injection at Black Hat USA in 2012, and the weakness still exists in the protocol today.

Air navigation providers counter this by cross-checking ADS-B against primary radar and
multilateration. This project explores how much a **single, low-cost receiver** can catch on
its own using physics and behaviour checks, and is honest about what it cannot catch.

## Results

The detector was measured on 20 simulated 40-minute captures over London (about 10,000
messages and 53 aircraft each), with 21 labelled attacks injected into every capture.

| Attack | What the attacker does | Detected |
|---|---|---|
| Ghost swarm | Floods the display with 12 fake aircraft at once (denial of view) | 240/240 (100%) |
| Ghost aircraft (careful) | Kinematically perfect fake track | 20/20 (100%) |
| Ghost aircraft (naive) | Fake track whose reported speed doesn't match its movement | 20/20 (100%) |
| Position jump | Moves a real aircraft 45 km sideways for a minute | 20/20 (100%) |
| Duplicate ICAO | Impostor copies a real aircraft's identity | 20/20 (100%) |
| Altitude spoof | Reports a real aircraft ~10,000 ft lower than it is | 20/20 (100%) |
| Frozen replay | Position stops changing while reported speed stays high | 20/20 (100%) |
| Beyond radio horizon | Low aircraft reported 250 km away | 20/20 (100%) |
| Fake emergency | Sets squawk 7700 on a normal flight | 20/20 (100%, raised for verification) |
| Gradual drift | Walks a real aircraft sideways slowly, then back | 0/20 (0%) |
| **All attacks** | | **400/420 (95%)** |

| False positives on genuine aircraft | Rate |
|---|---|
| Default airport list | 20/640 (3.1%) |
| With local airfields added (`--airfields`) | 0/640 (0.0%) |

The false positives are light aircraft from small airfields (Redhill, Shoreham) that are
hidden by terrain until they climb, so they appear mid-coverage like a ghost. Adding local
airfields removes them, which is how the tool would be tuned for a real site.

Reproduce: `python -m adsbguard benchmark --runs 20`

## How it works

Messages are grouped by ICAO address and split into physically consistent tracks. Each track
is then checked against things a real aircraft cannot do, or that the receiver could not hear:

| Check | Idea | Severity |
|---|---|---|
| `BEYOND_RADIO_HORIZON` | 1090 MHz is line-of-sight. A 3,000 ft aircraft 250 km away is below the horizon, so the message must come from somewhere closer | High |
| `POSITION_JUMP` | Implied ground speed above 750 kt (no airliner flies that fast) | High |
| `DUPLICATE_ICAO` | The same 24-bit address transmitting from two places at once, with messages interleaved | High |
| `ALTITUDE_JUMP` | Altitude change faster than 8,000 ft/min | High |
| `FROZEN_POSITION` | Reported speed is high but position does not move (replay) | High |
| `GHOST_TRACK` / `GHOST_APPEARANCE` | Real aircraft enter coverage at its edge or take off from an airport. A track that appears and vanishes high up in the middle of good coverage is suspicious | High / Medium |
| `GHOST_SWARM` | 5 or more ghosts appearing within 60 s in a 30 km area | Critical |
| `VELOCITY_MISMATCH` | Reported speed vs. speed actually travelled, compared over 20-90 s | Medium |
| `HEADING_MISMATCH` | Reported heading vs. actual direction of travel (ignored while turning) | Medium |
| `BARO_GEO_DIVERGENCE` | Barometric and GPS altitude drift apart, compared with that aircraft's own normal gap | Medium |
| `EMERGENCY_SQUAWK` | 7500 / 7600 / 7700: not proof of spoofing, but must be verified by voice before acting | Info |
| `INVALID_IDENTITY` | Malformed ICAO address or callsign | Low |

Each aircraft starts with a trust score of 100, which drops with every finding. The result is
one of three verdicts: **trusted**, **suspicious** or **likely spoofed**. Findings are mapped
to MITRE ATT&CK for ICS (T0856 Spoof Reporting Message, T0832 Manipulation of View, T0815
Denial of View), and the report includes a recommended response for each type.

## Quick start

```bash
git clone https://github.com/Khanu123/adsb-spoofing-detector
cd adsb-spoofing-detector
pip install -r requirements.txt

# analyse the included sample capture and score it against its labels
python -m adsbguard analyse data/sample_capture.csv --labels data/sample_labels.csv

# make a new labelled capture, or benchmark across many
python -m adsbguard simulate --seed 42
python -m adsbguard benchmark --runs 20 --airfields data/local_airfields.csv
```

Sample output:

```
10,098 messages from 53 aircraft
  44c123  WZZ9558  trust   0  likely spoofed  POSITION_JUMP, VELOCITY_MISMATCH
  4b50ac  EZY7786  trust   0  likely spoofed  FROZEN_POSITION, POSITION_JUMP, VELOCITY_MISMATCH
  41536c  EZY2014  trust   0  likely spoofed  GHOST_SWARM, GHOST_TRACK
  ... 13 more ghost and swarm tracks ...
  4a8d41  SHT5806  trust  20  likely spoofed  ALTITUDE_JUMP, BARO_GEO_DIVERGENCE
  41e558  AFR69    trust  45  likely spoofed  DUPLICATE_ICAO
  416675  KLM4264  trust  45  likely spoofed  BEYOND_RADIO_HORIZON
  43cd4b  GPCVT    trust  75  suspicious      GHOST_APPEARANCE
Detected 20/21 attacks, 1/32 false positives
```

The full report is in [`reports/report.md`](reports/report.md), with machine-readable output
in [`reports/report.json`](reports/report.json).

## Using real data

The tool reads two common formats:

- **OpenSky Network state vectors** (CSV): `python -m adsbguard analyse capture.csv`
- **dump1090 / readsb `aircraft.json` snapshots** from your own RTL-SDR receiver:
  `python -m adsbguard analyse "snapshots/*.json" --format dump1090 --rx-lat 51.11 --rx-lon -0.19`

Set your receiver's position and antenna height with `--rx-lat`, `--rx-lon` and `--rx-height`,
and list local airfields and helipads with `--airfields`, since the radio-horizon and ghost
checks depend on both.

**Receive only.** Listening to ADS-B is legal in the UK, but transmitting on 1090 MHz without
a licence is an offence under the Wireless Telegraphy Act 2006. The attacks in this project are
only ever simulated in software.

## Testing

```bash
pip install -r requirements-dev.txt
pytest -q          # 27 tests: geometry, every detector, loaders, CLI, quality guard rails
```

CI runs lint, the tests and a 10-capture benchmark on every push. The quality test fails the
build if a change lowers detection or raises false positives.

## Limitations

- **Single receiver.** One receiver cannot measure where a signal really came from. The
  gradual drift attack keeps speed and heading believable, so it is missed. Catching it needs
  multilateration (comparing arrival times at three or more receivers) or primary radar.
- **Simulated evaluation.** There is no public dataset of real ADS-B attacks with ground truth,
  so the numbers come from a simulator. The simulator uses realistic aircraft performance,
  Gatwick and Heathrow procedures, holding patterns, line-of-sight reception, dropped messages,
  coverage gaps and light aircraft, but real traffic will be messier.
- **Terrain is not modelled.** Hills and buildings hide low aircraft. This is handled with
  airport and airfield exemptions, but a site survey would tune it better.

## Roadmap

- Multilateration with several receivers to catch slow drift attacks
- Live mode that polls a local dump1090 feed and raises alerts in real time
- Cross-check callsigns against published flight schedules

## Project structure

```
adsbguard/
  detectors.py   every spoofing check
  engine.py      runs the checks, trust scores, ATT&CK mapping
  simulate.py    realistic labelled traffic and attack generator
  evaluate.py    detection rate and false-positive measurement
  report.py      Markdown and JSON reports with response guidance
  plot.py        maps of genuine vs suspicious traffic
  io.py          OpenSky CSV and dump1090 JSON loaders
  cli.py         analyse / simulate / benchmark commands
tests/           27 pytest tests
data/            sample capture, labels and local airfields
docs/            maps used in this README
```

![Overview map](docs/map_overview.png)

## Author

**Umar Khan Muhammad**, Cyber Security graduate (BSc Hons, 2:1), Crawley.
[Portfolio](https://khanu123.github.io) · [LinkedIn](https://www.linkedin.com/in/umar-khan-muhammad-0200b524a) · [GitHub](https://github.com/Khanu123)
