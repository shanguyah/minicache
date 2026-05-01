"""
MiniCache TCP server.

One thread per client, shared MiniCache instance.
Each client connection is handled in a tight read-dispatch-write loop
until the client sends QUIT or closes the connection.
"""

import socket
import threading
import logging
from typing import Optional

from minicache.cache import MiniCache
from minicache import protocol as proto

logger = logging.getLogger("minicache.server")


class ClientHandler(threading.Thread):
    def __init__(self, conn: socket.socket, addr: tuple, cache: MiniCache):
        super().__init__(daemon=True)
        self.conn = conn
        self.addr = addr
        self.cache = cache

    def run(self):
        logger.info("Client connected: %s:%d", *self.addr)
        with self.conn:
            f = self.conn.makefile("rw", encoding="utf-8", newline="\n")
            try:
                for line in f:
                    response = self._dispatch(line)
                    if response is None:          # QUIT
                        break
                    f.write(response)
                    f.flush()
            except (ConnectionResetError, BrokenPipeError):
                pass
            except Exception as e:
                logger.exception("Unhandled error for %s:%d: %s", *self.addr, e)
        logger.info("Client disconnected: %s:%d", *self.addr)

    def _dispatch(self, line: str) -> Optional[str]:
        try:
            cmd, args = proto.parse(line)
        except proto.ProtocolError as e:
            return proto.error(str(e))

        match cmd:
            case "PING":
                return proto.pong()

            case "SET":
                return self._cmd_set(args)

            case "GET":
                if len(args) != 1:
                    return proto.error("GET requires exactly 1 argument")
                return proto.bulk(self.cache.get(args[0]))

            case "DEL":
                if len(args) != 1:
                    return proto.error("DEL requires exactly 1 argument")
                return proto.integer(self.cache.delete(args[0]))

            case "TTL":
                if len(args) != 1:
                    return proto.error("TTL requires exactly 1 argument")
                return proto.integer(self.cache.ttl(args[0]))

            case "KEYS":
                return proto.array(self.cache.keys())

            case "FLUSH":
                self.cache.flush()
                return proto.ok()

            case "QUIT":
                return None  # signal to close connection

            case _:
                return proto.error(f"unknown command '{cmd}'")

    def _cmd_set(self, args: list[str]) -> str:
        # SET key value [EX seconds]
        if len(args) < 2:
            return proto.error("SET requires at least 2 arguments: key value")
        key, value = args[0], args[1]
        ttl: Optional[int] = None

        if len(args) >= 4 and args[2].upper() == "EX":
            try:
                ttl = int(args[3])
                if ttl <= 0:
                    return proto.error("EX value must be a positive integer")
            except ValueError:
                return proto.error(f"invalid EX value: {args[3]!r}")

        self.cache.set(key, value, ttl)
        return proto.ok()


class Server:
    def __init__(self, host: str = "0.0.0.0", port: int = 6380):
        self.host = host
        self.port = port
        self.cache = MiniCache()
        self._sock: Optional[socket.socket] = None

    def start(self):
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self._sock.listen(128)
        logger.info("MiniCache listening on %s:%d", self.host, self.port)

        try:
            while True:
                conn, addr = self._sock.accept()
                ClientHandler(conn, addr, self.cache).start()
        except KeyboardInterrupt:
            logger.info("Shutting down.")
        finally:
            self._sock.close()
