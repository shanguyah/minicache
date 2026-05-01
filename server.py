"""Server entry point."""

import argparse
import logging

from minicache.server import Server


def main():
    parser = argparse.ArgumentParser(description="MiniCache server")
    parser.add_argument("--host", default="0.0.0.0", help="Bind address (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=6380, help="Port (default: 6380)")
    parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    args = parser.parse_args()

    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    Server(host=args.host, port=args.port).start()


if __name__ == "__main__":
    main()
