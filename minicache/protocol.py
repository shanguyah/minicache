"""
MiniCache wire protocol.

Inspired by Redis's RESP but simplified to plain text for readability.

Client → Server (newline-terminated):
  PING
  SET <key> <value> [EX <seconds>]
  GET <key>
  DEL <key>
  TTL <key>
  KEYS
  FLUSH
  QUIT

Server → Client:
  +<simple string>   simple string  e.g. +OK, +PONG
  -<error message>   error          e.g. -ERR wrong number of args
  :<integer>         integer        e.g. :1, :-1
  $<value>           bulk string    e.g. $hello   (nil = $)
  *<n> <v1> <v2>...  array          e.g. *3 foo bar baz
"""

from __future__ import annotations
from typing import Optional


class ProtocolError(Exception):
    pass


# ------------------------------------------------------------------ #
# Encoding helpers (server → client)                                 #
# ------------------------------------------------------------------ #

def ok() -> str:
    return "+OK\n"

def pong() -> str:
    return "+PONG\n"

def error(msg: str) -> str:
    return f"-ERR {msg}\n"

def integer(n: int) -> str:
    return f":{n}\n"

def bulk(value: Optional[str]) -> str:
    if value is None:
        return "$\n"          # nil
    return f"${value}\n"

def array(items: list[str]) -> str:
    if not items:
        return "*0\n"
    return f"*{len(items)} " + " ".join(items) + "\n"


# ------------------------------------------------------------------ #
# Parsing (client → server)                                           #
# ------------------------------------------------------------------ #

def parse(line: str) -> tuple[str, list[str]]:
    """
    Parse a raw command line into (command, args).
    Raises ProtocolError on malformed input.
    """
    parts = line.strip().split()
    if not parts:
        raise ProtocolError("empty command")
    return parts[0].upper(), parts[1:]
