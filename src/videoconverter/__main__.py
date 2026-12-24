from __future__ import annotations

import argparse
import sys


def main() -> None:
    parser = argparse.ArgumentParser(description="VideoConverter desktop app or headless CLI.")
    parser.add_argument("--cli", action="store_true", help="Run the command-line converter.")
    args, remaining = parser.parse_known_args()
    if args.cli:
        from .cli import main as cli_main
        original = sys.argv
        try:
            sys.argv = [original[0], *remaining]
            raise SystemExit(cli_main())
        finally:
            sys.argv = original
    from .gui import main as gui_main
    gui_main()


if __name__ == "__main__":
    main()
