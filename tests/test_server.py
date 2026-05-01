"""Integration tests — spin up a real server, connect with a socket."""

import socket
import threading
import time
import pytest

from minicache.server import Server


@pytest.fixture(scope="module")
def server_addr():
    srv = Server(host="127.0.0.1", port=16380)
    t = threading.Thread(target=srv.start, daemon=True)
    t.start()
    time.sleep(0.1)   # let the server start
    yield ("127.0.0.1", 16380)


@pytest.fixture
def conn(server_addr):
    host, port = server_addr
    sock = socket.create_connection((host, port), timeout=2)
    f = sock.makefile("rw", encoding="utf-8", newline="\n")
    yield f
    f.write("QUIT\n")
    f.flush()
    sock.close()


def cmd(f, line: str) -> str:
    f.write(line + "\n")
    f.flush()
    return f.readline().rstrip("\n")


def test_ping(conn):
    assert cmd(conn, "PING") == "+PONG"


def test_set_get(conn):
    cmd(conn, "SET foo bar")
    assert cmd(conn, "GET foo") == "$bar"


def test_get_nil(conn):
    assert cmd(conn, "GET __no_such_key__") == "$"


def test_del(conn):
    cmd(conn, "SET todel bye")
    assert cmd(conn, "DEL todel") == ":1"
    assert cmd(conn, "GET todel") == "$"


def test_del_missing(conn):
    assert cmd(conn, "DEL __missing__") == ":0"


def test_ttl_no_expiry(conn):
    cmd(conn, "SET persistent val")
    assert cmd(conn, "TTL persistent") == ":-1"


def test_set_with_ex(conn):
    cmd(conn, "SET expiring soon EX 5")
    resp = cmd(conn, "TTL expiring")
    assert resp.startswith(":") and int(resp[1:]) > 0


def test_keys(conn):
    cmd(conn, "FLUSH")
    cmd(conn, "SET k1 v1")
    cmd(conn, "SET k2 v2")
    resp = cmd(conn, "KEYS")
    assert resp.startswith("*2")
    assert "k1" in resp and "k2" in resp


def test_flush(conn):
    cmd(conn, "SET tmp 1")
    cmd(conn, "FLUSH")
    assert cmd(conn, "KEYS") == "*0"


def test_unknown_command(conn):
    resp = cmd(conn, "INVALID")
    assert resp.startswith("-ERR")
