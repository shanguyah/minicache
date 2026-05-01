# MiniCache

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-passing-brightgreen)](#running-tests)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)](Dockerfile)

A **Redis-inspired in-memory key-value store** built from scratch in Python.

MiniCache implements a TCP server with a custom text protocol, TTL-based key expiry via a min-heap, and thread-safe concurrent access — zero external dependencies.

---

## Features

| Feature | Details |
|---|---|
| **TCP server** | Handles multiple clients concurrently via one thread per connection |
| **TTL expiry** | O(log n) scheduling with a min-heap; lazy eviction on access |
| **Thread safety** | All cache operations protected by a reentrant lock |
| **Custom protocol** | RESP-inspired text protocol — easy to inspect with `nc` |
| **Interactive CLI** | Coloured REPL client with command history |
| **Docker** | Single-command deployment |

---

## Quickstart

**Option 1 — Docker**
```bash
docker compose up
```

**Option 2 — Python**
```bash
git clone https://github.com/you/minicache.git
cd minicache
python server.py          # default: 0.0.0.0:6380
```

**Connect with the CLI client**
```bash
python client.py
```

---

## Commands

```
PING                      → PONG
SET <key> <value>         → OK
SET <key> <value> EX <n>  → OK  (expires in n seconds)
GET <key>                 → value or (nil)
DEL <key>                 → 1 (deleted) or 0 (not found)
TTL <key>                 → seconds remaining | -1 no TTL | -2 not found
KEYS                      → list of all keys
FLUSH                     → delete everything
QUIT                      → close connection
```

---

## Example session

```
127.0.0.1:6380> SET user:1 alice
OK
127.0.0.1:6380> SET session:abc token123 EX 30
OK
127.0.0.1:6380> GET user:1
"alice"
127.0.0.1:6380> TTL session:abc
(integer) 28
127.0.0.1:6380> KEYS
(2 keys)
  1) user:1
  2) session:abc
127.0.0.1:6380> DEL user:1
(integer) 1
127.0.0.1:6380> GET user:1
(nil)
```

You can also connect with `nc` or `telnet` — the protocol is plain text:

```bash
echo -e "SET foo bar\nGET foo\nQUIT\n" | nc localhost 6380
```

---

## Architecture

```
minicache/
├── cache.py      # Core engine — MiniCache class, TTL heap, locking
├── protocol.py   # Wire protocol — encode/decode helpers
└── server.py     # TCP server — socket accept loop, ClientHandler threads

server.py         # Entry point (CLI args, logging config)
client.py         # Interactive REPL client
tests/
├── test_cache.py   # Unit tests — cache logic, TTL, concurrency
└── test_server.py  # Integration tests — full TCP round-trips
```

**Data flow:**

```
Client ──TCP──► ClientHandler (thread)
                     │
                     ▼
               protocol.parse()
                     │
                     ▼
               MiniCache (shared, locked)
                     │
                 ┌───┴────────┐
                 │  _store    │  ← dict[str, CacheEntry]
                 │  _ttl_heap │  ← min-heap [(expires_at, key)]
                 └────────────┘
```

---

## Running Tests

```bash
pip install pytest
pytest -v
```

Expected output:
```
tests/test_cache.py::test_set_and_get            PASSED
tests/test_cache.py::test_ttl_with_expiry        PASSED
tests/test_cache.py::test_key_expires            PASSED
tests/test_cache.py::test_concurrent_writes      PASSED
...
tests/test_server.py::test_ping                  PASSED
tests/test_server.py::test_set_get               PASSED
tests/test_server.py::test_set_with_ex           PASSED
...
21 passed in 1.2s
```

---

## Design Decisions

**Why one thread per client?**
Simple, readable, and sufficient for a learning/demo project. A production system would use `asyncio` or an event loop (like Redis itself does with `ae`).

**Why a min-heap for TTL?**
Eviction checks are O(log n) for insert and O(log n) amortised for cleanup, rather than O(n) scanning every key on every access.

**Why lazy eviction?**
Keys are only truly removed when accessed or when `KEYS`/`size()` is called. This avoids a background sweeper thread while still being correct — expired keys are never returned to callers.

---

## License

MIT
