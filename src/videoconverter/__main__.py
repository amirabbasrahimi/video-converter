from __future__ import annotations

import argparse
import sys


def main() -> None:
    parser = argparse.ArgumentParser(description="VideoConverter desktop app or headless CLI.")
    parser.add_argument("--cli", action="store_true", help="Run the command-line converter.")
    parser.add_argument("--web", action="store_true", help="Run the local browser interface.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args, remaining = parser.parse_known_args()
    if args.web:
        from .web.app import main as web_main
        original = sys.argv
        try:
            sys.argv = [original[0], "--host", args.host, "--port", str(args.port)]
            if args.no_browser:
                sys.argv.append("--no-browser")
            web_main()
        finally:
            sys.argv = original
        return
    if args.cli:
        from .cli import main as cli_main
        original = sys.argv
        try:
            sys.argv = [original[0], *remaining]
            raise SystemExit(cli_main())
        finally:
            sys.argv = original
    from .desktop import main as gui_main
    gui_main()


if __name__ == "__main__":
    main()
