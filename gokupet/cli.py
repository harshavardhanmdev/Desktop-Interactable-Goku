"""Command line arguments. These override saved settings for one run."""

from __future__ import annotations

import argparse


def parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="goku-pet",
        description="A pixel art Goku who lives on your desktop.",
    )
    p.add_argument(
        "--scale",
        choices=["small", "medium", "large"],
        help="On screen size of the pet.",
    )
    p.add_argument(
        "--idle-minutes",
        type=float,
        metavar="M",
        help="Minutes of no interaction before Goku charges a Kamehameha at your cursor.",
    )
    p.add_argument(
        "--no-window-platforms",
        action="store_true",
        help="Do not let Goku stand on other application windows.",
    )
    p.add_argument(
        "--no-bubbles",
        action="store_true",
        help="Disable the occasional speech bubbles.",
    )
    p.add_argument(
        "--follow-mouse",
        action="store_true",
        help="Goku follows the cursor around instead of wandering.",
    )
    p.add_argument(
        "--debug",
        action="store_true",
        help="Show a small on screen readout of the current state.",
    )
    return p.parse_args(argv)
