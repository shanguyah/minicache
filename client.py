#!/usr/bin/env python3
"""
MiniCache interactive CLI client.

Usage:
  python client.py                     # connect to localhost:6380
  python client.py --host 1.2.3.4 --port 6380
"""

import socket
import argparse
import sys
import readline  # noqa: F401 — enables arrow-key history in REPL


BANNER = """\
  __  __ _       _  ____           _
 |  \\/  (_)_ __ (_)/ ___|__ _  ___| |__   ___
 | |\\/| | | '_ \\| | |   / _` |/ __| '_ \\ / _ \\
 | |  | | | | | | | |__| (_| | (__| | | |  __/
 |_|  |_|_|_| |_|_|\\____\\__,_|\\___|_| |_|\\___|

 Connected. Type HELP for commands, QUIT to exit.
"""

HELP_TEXT = """\
Commands:
  PING                      — health check
  SET <key> <value> [EX n]  — store a value, optional TTL in seconds
  GET <key>                 — retrieve a value
  DEL <key>                 — delete a key
  TTL <key>                 — remaining TTL (-1 no expiry, -2 missing)
  KEYS                      — list all keys
  FLUSH                     — delete all keys
  QUIT                      — disconnect
"""


def connect(host: str, port: int) -> tuple:
    sock = socket.create_connection((host, port), timeout=5)
    f = sock.makefile("rw", encoding="utf-8", newline="\n")
    return sock, f


def run_repl(host: str, port: int):
    try:
        sock, f = connect(host, port)
    except (ConnectionRefusedError, OSError) as e:
        print(f"✗ Could not connect to {host}:{port} — {e}", file=sys.stderr)
        sys.exit(1)

    print(BANNER)

    with sock:
        while True:
            try:
                line = input(f"\033[32m{host}:{port}>\033[0m ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nBye.")
                break

            if not line:
                continue

            if line.upper() == "HELP":
                print(HELP_TEXT)
                continue

            f.write(line + "\n")
            f.flush()

            response = f.readline().rstrip("\n")
            _print_response(response)

            if line.upper() == "QUIT":
                break


def _print_response(resp: str):
    if not resp:
        print("\033[33m(no response)\033[0m")
        return

    prefix, _, body = resp.partition(" ") if " " in resp else (resp[0], "", resp[1:])
    tag = resp[0]

    if tag == "+":
        print(f"\033[32m{resp[1:].strip()}\033[0m")
    elif tag == "-":
        print(f"\033[31m{resp[1:].strip()}\033[0m")
    elif tag == ":":
        print(f"\033[36m(integer) {resp[1:].strip()}\033[0m")
    elif tag == "$":
        val = resp[1:].strip()
        if val == "":
            print("\033[33m(nil)\033[0m")
        else:
            print(f'"{val}"')
    elif tag == "*":
        parts = resp.split()
        count = parts[0][1:]
        keys = parts[1:]
        print(f"\033[36m({count} keys)\033[0m")
        for i, k in enumerate(keys, 1):
            print(f"  {i}) {k}")
    else:
        print(resp)


def main():
    parser = argparse.ArgumentParser(description="MiniCache CLI client")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=6380)
    args = parser.parse_args()
    run_repl(args.host, args.port)


if __name__ == "__main__":
    main()
