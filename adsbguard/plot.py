"""Draw the capture as a map: genuine traffic in grey, findings in colour."""
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                      # noqa: E402
from matplotlib.lines import Line2D                  # noqa: E402

from .detectors import group_by_icao, associate      # noqa: E402
from .geo import destination, radio_horizon_km       # noqa: E402
from .models import LONDON_AIRPORTS, SEVERITY_RANK   # noqa: E402

COLOURS = {"critical": "#b4001e", "high": "#e4572e", "medium": "#f3a712",
           "low": "#6a8eae", "info": "#4c9f70"}


def draw_map(result, states, path, airports=LONDON_AIRPORTS, title=None, extent_km=160):
    rx = result.receiver
    fig, ax = plt.subplots(figsize=(10, 8.6), dpi=130)
    ax.set_facecolor("#f7f9fb")
    lat_scale = math.cos(math.radians(rx.lat))

    for icao, pts in group_by_icao(states).items():
        summary = result.aircraft.get(icao)
        worst = summary.worst if summary else "none"
        rank = SEVERITY_RANK.get(worst, -1)
        dup = summary and any(a.code == "DUPLICATE_ICAO" for a in summary.alerts)
        parts = associate(pts)[0] if dup else [pts]     # impostor drawn separately
        for part in parts:
            lons = [p.lon for p in part]
            lats = [p.lat for p in part]
            if rank >= SEVERITY_RANK["medium"]:
                ax.plot(lons, lats, "-", lw=1.4, color=COLOURS[worst], alpha=0.85, zorder=3)
            else:
                ax.plot(lons, lats, "-", lw=0.8, color="#9aa5b1", alpha=0.7, zorder=2)

    for a in result.alerts:
        if SEVERITY_RANK[a.severity] >= SEVERITY_RANK["medium"]:
            ax.plot(a.lon, a.lat, "o", ms=7, mfc="none", mec=COLOURS[a.severity], mew=1.6, zorder=4)

    for ap in airports:
        ax.plot(ap.lon, ap.lat, "^", color="#22313f", ms=6, zorder=5)
        ax.annotate(ap.code, (ap.lon, ap.lat), xytext=(4, 4), textcoords="offset points",
                    fontsize=7.5, color="#22313f")
    ax.plot(rx.lon, rx.lat, "*", color="#1f6fb2", ms=15, mec="white", zorder=6)
    ax.annotate("Receiver", (rx.lon, rx.lat), xytext=(6, -12), textcoords="offset points",
                fontsize=8.5, color="#1f6fb2", fontweight="bold")

    for alt_ft, label in ((3000, "3,000 ft"), (10000, "10,000 ft")):
        r = radio_horizon_km(rx.height_m, alt_ft * 0.3048)
        ring = [destination(rx.lat, rx.lon, b, r) for b in range(0, 361, 3)]
        ax.plot([p[1] for p in ring], [p[0] for p in ring], "--", lw=0.8, color="#1f6fb2",
                alpha=0.45, zorder=1)
        top = destination(rx.lat, rx.lon, 20, r)
        ax.annotate(f"line-of-sight at {label}", (top[1], top[0]), fontsize=7, color="#1f6fb2",
                    alpha=0.8)

    dlat = extent_km / 111.0
    dlon = dlat / lat_scale
    ax.set_xlim(rx.lon - dlon, rx.lon + dlon)
    ax.set_ylim(rx.lat - dlat, rx.lat + dlat)
    ax.set_aspect(1 / lat_scale)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(alpha=0.25)
    ax.set_title(title or "ADS-B integrity: genuine traffic (grey) vs findings (colour)",
                 fontsize=12, fontweight="bold", color="#16324f")
    handles = [Line2D([], [], color="#9aa5b1", lw=1.2, label="Trusted track")]
    handles += [Line2D([], [], marker="o", ls="", mfc="none", mec=COLOURS[s], mew=1.6,
                       label=f"{s.capitalize()} finding") for s in ("critical", "high", "medium")]
    handles += [Line2D([], [], marker="^", ls="", color="#22313f", label="Airport"),
                Line2D([], [], marker="*", ls="", color="#1f6fb2", ms=11, label="Receiver")]
    ax.legend(handles=handles, loc="lower left", fontsize=8, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
