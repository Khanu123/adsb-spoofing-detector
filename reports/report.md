# ADS-B Integrity Report

**Capture:** 2026-12-02 14:00:01 UTC to 14:40:01 UTC  
**Receiver:** 51.1150, -0.1870 (antenna 15 m)  
**Aircraft seen:** 53  
**Messages:** 10,098

## Summary

| Verdict | Aircraft |
|---|---|
| Likely spoofed | 19 |
| Suspicious | 1 |
| Trusted | 33 |

| Severity | Alerts |
|---|---|
| Critical | 12 |
| High | 21 |
| Medium | 5 |
| Low | 1 |
| Info | 1 |

## Aircraft needing attention

| ICAO | Callsign | Trust | Verdict | Findings |
|---|---|---|---|---|
| `41536c` | EZY2014 | 0 | likely spoofed | GHOST_SWARM, GHOST_TRACK |
| `4332e4` | WZZ6157 | 0 | likely spoofed | GHOST_SWARM, GHOST_TRACK |
| `43592b` | NAX2999 | 0 | likely spoofed | GHOST_SWARM, GHOST_TRACK |
| `44c123` | WZZ9558 | 0 | likely spoofed | POSITION_JUMP, VELOCITY_MISMATCH |
| `4541d0` | SHT9392 | 0 | likely spoofed | GHOST_SWARM, GHOST_TRACK |
| `45b6b4` | VIR3857 | 0 | likely spoofed | GHOST_SWARM, GHOST_TRACK |
| `46af76` | AFR2661 | 0 | likely spoofed | GHOST_SWARM, GHOST_TRACK |
| `470833` | UAE2593 | 0 | likely spoofed | GHOST_SWARM, GHOST_TRACK |
| `47b7ac` | KLM9050 | 0 | likely spoofed | GHOST_SWARM, GHOST_TRACK |
| `48bc5d` | VIR6807 | 0 | likely spoofed | GHOST_SWARM, GHOST_TRACK |
| `4b50ac` | EZY7786 | 0 | likely spoofed | FROZEN_POSITION, POSITION_JUMP, VELOCITY_MISMATCH |
| `4c9430` | EZY2503 | 0 | likely spoofed | GHOST_SWARM, GHOST_TRACK |
| `4ea756` | DLH5298 | 0 | likely spoofed | GHOST_SWARM, GHOST_TRACK |
| `4fe726` | TUI560 | 0 | likely spoofed | GHOST_SWARM, GHOST_TRACK |
| `4a48c2` | UAE8422 | 20 | likely spoofed | GHOST_TRACK, VELOCITY_MISMATCH |
| `4a8d41` | SHT5806 | 20 | likely spoofed | ALTITUDE_JUMP, BARO_GEO_DIVERGENCE |
| `416675` | KLM4264 | 45 | likely spoofed | BEYOND_RADIO_HORIZON |
| `41e558` | AFR69 | 45 | likely spoofed | DUPLICATE_ICAO |
| `4ece8f` | RYR1588 | 45 | likely spoofed | GHOST_TRACK |
| `43cd4b` | GPCVT | 75 | suspicious | GHOST_APPEARANCE |
| `40bfca` | GBSMH | 90 | trusted | GHOST_DISAPPEARANCE |
| `4216fd` | WZZ7638 | 100 | trusted | EMERGENCY_SQUAWK |

## Findings

### `41536c` EZY2014 - trust 0/100 (likely spoofed)

- **CRITICAL GHOST_SWARM** at 14:33:21 UTC (50.887, -0.077): One of 12 new tracks that appeared within 60 s in a 30 km area  
  ATT&CK for ICS: T0815 Denial of View
- **HIGH GHOST_TRACK** at 14:33:21 UTC (50.887, -0.077): Track appeared and vanished mid-coverage (27 km from receiver) after 3.0 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `4332e4` WZZ6157 - trust 0/100 (likely spoofed)

- **CRITICAL GHOST_SWARM** at 14:33:30 UTC (50.955, 0.048): One of 12 new tracks that appeared within 60 s in a 30 km area  
  ATT&CK for ICS: T0815 Denial of View
- **HIGH GHOST_TRACK** at 14:33:30 UTC (50.955, 0.048): Track appeared and vanished mid-coverage (24 km from receiver) after 3.0 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `43592b` NAX2999 - trust 0/100 (likely spoofed)

- **CRITICAL GHOST_SWARM** at 14:33:53 UTC (50.814, 0.057): One of 12 new tracks that appeared within 60 s in a 30 km area  
  ATT&CK for ICS: T0815 Denial of View
- **HIGH GHOST_TRACK** at 14:33:53 UTC (50.814, 0.057): Track appeared and vanished mid-coverage (38 km from receiver) after 2.9 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `44c123` WZZ9558 - trust 0/100 (likely spoofed)

- **HIGH POSITION_JUMP** at 14:15:02 UTC (51.363, 1.590): Position jumped 44.0 km in 6 s (implied 14,240 kt)  
  ATT&CK for ICS: T0832 Manipulation of View
- **HIGH POSITION_JUMP** at 14:16:01 UTC (50.926, 1.183): Position jumped 46.1 km in 6 s (implied 14,927 kt)  
  ATT&CK for ICS: T0832 Manipulation of View
- **MEDIUM VELOCITY_MISMATCH** at 14:15:02 UTC (51.363, 1.590): Reports 470 kt but moves at 3473 kt  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `4541d0` SHT9392 - trust 0/100 (likely spoofed)

- **CRITICAL GHOST_SWARM** at 14:33:34 UTC (50.819, 0.041): One of 12 new tracks that appeared within 60 s in a 30 km area  
  ATT&CK for ICS: T0815 Denial of View
- **HIGH GHOST_TRACK** at 14:33:34 UTC (50.819, 0.041): Track appeared and vanished mid-coverage (37 km from receiver) after 2.8 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `45b6b4` VIR3857 - trust 0/100 (likely spoofed)

- **CRITICAL GHOST_SWARM** at 14:33:54 UTC (50.964, 0.069): One of 12 new tracks that appeared within 60 s in a 30 km area  
  ATT&CK for ICS: T0815 Denial of View
- **HIGH GHOST_TRACK** at 14:33:54 UTC (50.964, 0.069): Track appeared and vanished mid-coverage (25 km from receiver) after 2.8 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `46af76` AFR2661 - trust 0/100 (likely spoofed)

- **CRITICAL GHOST_SWARM** at 14:33:54 UTC (50.876, -0.010): One of 12 new tracks that appeared within 60 s in a 30 km area  
  ATT&CK for ICS: T0815 Denial of View
- **HIGH GHOST_TRACK** at 14:33:54 UTC (50.876, -0.010): Track appeared and vanished mid-coverage (29 km from receiver) after 2.9 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `470833` UAE2593 - trust 0/100 (likely spoofed)

- **CRITICAL GHOST_SWARM** at 14:33:35 UTC (50.811, 0.150): One of 12 new tracks that appeared within 60 s in a 30 km area  
  ATT&CK for ICS: T0815 Denial of View
- **HIGH GHOST_TRACK** at 14:33:35 UTC (50.811, 0.150): Track appeared and vanished mid-coverage (41 km from receiver) after 2.9 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `47b7ac` KLM9050 - trust 0/100 (likely spoofed)

- **CRITICAL GHOST_SWARM** at 14:33:45 UTC (50.919, -0.023): One of 12 new tracks that appeared within 60 s in a 30 km area  
  ATT&CK for ICS: T0815 Denial of View
- **HIGH GHOST_TRACK** at 14:33:45 UTC (50.919, -0.023): Track appeared and vanished mid-coverage (25 km from receiver) after 2.9 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `48bc5d` VIR6807 - trust 0/100 (likely spoofed)

- **CRITICAL GHOST_SWARM** at 14:33:47 UTC (50.862, -0.105): One of 12 new tracks that appeared within 60 s in a 30 km area  
  ATT&CK for ICS: T0815 Denial of View
- **HIGH GHOST_TRACK** at 14:33:47 UTC (50.862, -0.105): Track appeared and vanished mid-coverage (29 km from receiver) after 2.9 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `4b50ac` EZY7786 - trust 0/100 (likely spoofed)

- **HIGH FROZEN_POSITION** at 14:05:08 UTC (50.904, 0.896): Reported 292 kt but position frozen for 4 consecutive messages  
  ATT&CK for ICS: T0856 Spoof Reporting Message
- **HIGH POSITION_JUMP** at 14:07:01 UTC (50.967, 0.690): Position jumped 16.0 km in 6 s (implied 5,199 kt)  
  ATT&CK for ICS: T0832 Manipulation of View
- **MEDIUM VELOCITY_MISMATCH** at 14:05:14 UTC (50.904, 0.896): Reports 290 kt but moves at 138 kt  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `4c9430` EZY2503 - trust 0/100 (likely spoofed)

- **CRITICAL GHOST_SWARM** at 14:33:43 UTC (50.940, 0.124): One of 12 new tracks that appeared within 60 s in a 30 km area  
  ATT&CK for ICS: T0815 Denial of View
- **HIGH GHOST_TRACK** at 14:33:43 UTC (50.940, 0.124): Track appeared and vanished mid-coverage (29 km from receiver) after 3.0 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `4ea756` DLH5298 - trust 0/100 (likely spoofed)

- **CRITICAL GHOST_SWARM** at 14:33:56 UTC (50.871, -0.017): One of 12 new tracks that appeared within 60 s in a 30 km area  
  ATT&CK for ICS: T0815 Denial of View
- **HIGH GHOST_TRACK** at 14:33:56 UTC (50.871, -0.017): Track appeared and vanished mid-coverage (30 km from receiver) after 2.9 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `4fe726` TUI560 - trust 0/100 (likely spoofed)

- **CRITICAL GHOST_SWARM** at 14:33:58 UTC (50.836, -0.013): One of 12 new tracks that appeared within 60 s in a 30 km area  
  ATT&CK for ICS: T0815 Denial of View
- **HIGH GHOST_TRACK** at 14:33:58 UTC (50.836, -0.013): Track appeared and vanished mid-coverage (33 km from receiver) after 3.0 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `4a48c2` UAE8422 - trust 20/100 (likely spoofed)

- **HIGH GHOST_TRACK** at 14:10:01 UTC (51.387, 0.065): Track appeared and vanished mid-coverage (35 km from receiver) after 6.0 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message
- **MEDIUM VELOCITY_MISMATCH** at 14:10:23 UTC (51.374, 0.053): Reports 486 kt but moves at 140 kt  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `4a8d41` SHT5806 - trust 20/100 (likely spoofed)

- **HIGH ALTITUDE_JUMP** at 14:17:19 UTC (51.164, 0.338): Altitude changed -9,593 ft in 6 s (-95,925 ft/min)  
  ATT&CK for ICS: T0832 Manipulation of View
- **MEDIUM BARO_GEO_DIVERGENCE** at 14:17:30 UTC (51.165, 0.366): GPS and barometric altitude disagree by 9,851 ft more than usual  
  ATT&CK for ICS: T0832 Manipulation of View

### `416675` KLM4264 - trust 45/100 (likely spoofed)

- **HIGH BEYOND_RADIO_HORIZON** at 14:11:41 UTC (50.299, -3.494): Received from 250 km at 3,000 ft, but line-of-sight limit is 141 km  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `41e558` AFR69 - trust 45/100 (likely spoofed)

- **HIGH DUPLICATE_ICAO** at 14:05:01 UTC (51.595, -0.836): ICAO 41e558 transmitting from two places at once (~71 km apart, 96 interleaved switches)  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `4ece8f` RYR1588 - trust 45/100 (likely spoofed)

- **HIGH GHOST_TRACK** at 14:20:01 UTC (51.191, -0.891): Track appeared and vanished mid-coverage (50 km from receiver) after 8.0 min, away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `43cd4b` GPCVT - trust 75/100 (suspicious)

- **MEDIUM GHOST_APPEARANCE** at 14:16:34 UTC (50.845, -0.293): Track appeared airborne 31 km from the receiver, inside coverage and away from any airport  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `40bfca` GBSMH - trust 90/100 (trusted)

- **LOW GHOST_DISAPPEARANCE** at 14:32:36 UTC (50.882, -0.278): Track vanished airborne 27 km from the receiver, inside coverage  
  ATT&CK for ICS: T0856 Spoof Reporting Message

### `4216fd` WZZ7638 - trust 100/100 (trusted)

- **INFO EMERGENCY_SQUAWK** at 14:18:22 UTC (51.704, -0.460): Squawking 7700 (general emergency): verify with ATC before acting  
  ATT&CK for ICS: T0856 Spoof Reporting Message (if not genuine)

## Recommended response

- **ALTITUDE_JUMP**: Ask ATC to confirm altitude with the crew (Mode C readback) before relying on it for separation.
- **BARO_GEO_DIVERGENCE**: Possible altitude tampering or a faulty altimeter: confirm with crew.
- **BEYOND_RADIO_HORIZON**: Physically impossible reception: treat as spoofed and look for a local transmitter.
- **DUPLICATE_ICAO**: Identify which track matches the filed flight plan and primary radar; the other is an impostor using a copied address.
- **EMERGENCY_SQUAWK**: Do not act on ADS-B alone: confirm the emergency with ATC/crew by voice.
- **FROZEN_POSITION**: Likely replay of old messages; verify the aircraft's real position.
- **GHOST_APPEARANCE**: Confirm with primary radar/MLAT and check for a nearby airfield or helicopter site missing from the airport list.
- **GHOST_DISAPPEARANCE**: Check whether the aircraft landed at an unlisted airfield or flew into a coverage gap before escalating.
- **GHOST_SWARM**: Treat as a denial-of-view attack. Alert the supervisor, fall back to primary radar, and look for a transmitter near the swarm's centre.
- **GHOST_TRACK**: Cross-check with primary radar or multilateration (MLAT). If there is no primary return, treat as a ghost and remove it from the controller's picture.
- **POSITION_JUMP**: Compare with the aircraft's previous track and MLAT; contact the crew via ATC if the jump persists.
- **VELOCITY_MISMATCH**: Movement does not match reported speed; verify with MLAT.

## Detection performance (labelled test data)

Detected **20 of 21** injected attacks (95%). False positives: **1 of 32** genuine aircraft (3%).

| Attack | Detected | Missed |
|---|---|---|
| altitude_spoof | 1/1 | - |
| beyond_horizon | 1/1 | - |
| duplicate_icao | 1/1 | - |
| fake_emergency | 1/1 | - |
| frozen_replay | 1/1 | - |
| ghost_consistent | 1/1 | - |
| ghost_naive | 1/1 | - |
| ghost_swarm | 12/12 | - |
| gradual_drift | 0/1 | 43f169 |
| position_jump | 1/1 | - |

---
Single-receiver analysis: findings are indicators, not proof. Confirm with primary radar or MLAT before acting.
