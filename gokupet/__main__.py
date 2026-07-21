"""Entry point: python -m gokupet, or the goku-pet console script."""

import sys

from .app import run


def main() -> int:
    return run()


if __name__ == "__main__":
    sys.exit(main())
