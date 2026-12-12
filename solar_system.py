#!/usr/bin/env python3
"""3D Solar System: offline desktop app.

    python solar_system.py                 # start with today's planet positions
    python solar_system.py saturn          # start zoomed in on Saturn
    python solar_system.py --date 2030-01-01 --speed 6
    python solar_system.py --help
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

BODY_IDS = ["sun", "mercury", "venus", "earth", "moon", "mars", "jupiter", "saturn", "uranus", "neptune"]
SPEED_LABELS = ["real time", "1 hour/s", "1 day/s", "1 week/s", "1 month/s", "3 months/s", "1 year/s"]


def parse_size(text: str) -> tuple[int, int]:
    try:
        w, h = (int(v) for v in text.lower().split("x"))
        if w < 320 or h < 240:
            raise ValueError
        return w, h
    except ValueError:
        raise argparse.ArgumentTypeError("use WIDTHxHEIGHT, for example 1600x900")


def parse_date(text: str) -> datetime:
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M"):
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    raise argparse.ArgumentTypeError("use YYYY-MM-DD or 'YYYY-MM-DD HH:MM' (UTC)")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(
        prog="solar_system.py",
        description="Interactive 3D model of the Solar System. Runs offline in its own window.")
    parser.add_argument("body", nargs="?", choices=BODY_IDS, metavar="BODY",
                        help="start zoomed in on a body: " + ", ".join(BODY_IDS))
    parser.add_argument("--date", type=parse_date, help="start date in UTC, YYYY-MM-DD (default: now)")
    parser.add_argument("--speed", type=int, default=3, choices=range(7), metavar="0-6",
                        help="time speed: " + ", ".join(f"{i}={s}" for i, s in enumerate(SPEED_LABELS)) + " (default 3)")
    parser.add_argument("--paused", action="store_true", help="start with time paused")
    parser.add_argument("--no-labels", action="store_true", help="hide the name labels")
    parser.add_argument("--no-orbits", action="store_true", help="hide the orbit lines")
    parser.add_argument("--fullscreen", action="store_true", help="start in full screen (F11 toggles)")
    parser.add_argument("--size", type=parse_size, help="window size, for example 1600x900")
    parser.add_argument("--screenshot", type=Path, metavar="FILE.png",
                        help="render one frame to a PNG file and exit, without opening a window")
    args = parser.parse_args(argv)

    try:
        from solar.app import Options, run
        from solar.orbits import days_since_j2000
    except ModuleNotFoundError as exc:
        sys.exit(f"{exc}.\nInstall the requirements first (see README):  pip install -r requirements.txt")

    run(Options(
        body=args.body,
        start_days=days_since_j2000(args.date) if args.date else None,
        speed_index=args.speed,
        paused=args.paused,
        labels=not args.no_labels,
        orbits=not args.no_orbits,
        fullscreen=args.fullscreen,
        size=args.size,
        screenshot=args.screenshot.resolve() if args.screenshot else None,
    ))


if __name__ == "__main__":
    main()
