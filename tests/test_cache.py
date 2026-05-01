"""Tests for MiniCache core engine."""

import time
import threading
import pytest

from minicache.cache import MiniCache


@pytest.fixture
def cache():
    return MiniCache()


# ------------------------------------------------------------------ #
# Basic operations                                                    #
# ------------------------------------------------------------------ #

def test_set_and_get(cache):
    cache.set("name", "alice")
    assert cache.get("name") == "alice"


def test_get_missing_key(cache):
    assert cache.get("ghost") is None


def test_overwrite(cache):
    cache.set("x", "1")
    cache.set("x", "2")
    assert cache.get("x") == "2"


def test_delete_existing(cache):
    cache.set("k", "v")
    assert cache.delete("k") == 1
    assert cache.get("k") is None


def test_delete_missing(cache):
    assert cache.delete("nope") == 0


def test_keys(cache):
    cache.set("a", "1")
    cache.set("b", "2")
    assert sorted(cache.keys()) == ["a", "b"]


def test_flush(cache):
    cache.set("a", "1")
    cache.set("b", "2")
    cache.flush()
    assert cache.size() == 0


# ------------------------------------------------------------------ #
# TTL                                                                 #
# ------------------------------------------------------------------ #

def test_ttl_no_expiry(cache):
    cache.set("k", "v")
    assert cache.ttl("k") == -1


def test_ttl_missing_key(cache):
    assert cache.ttl("ghost") == -2


def test_ttl_with_expiry(cache):
    cache.set("k", "v", ttl=10)
    remaining = cache.ttl("k")
    assert 0 < remaining <= 10


def test_key_expires(cache):
    cache.set("temp", "gone", ttl=1)
    assert cache.get("temp") == "gone"
    time.sleep(1.05)
    assert cache.get("temp") is None


def test_ttl_reports_minus_two_after_expiry(cache):
    cache.set("temp", "gone", ttl=1)
    time.sleep(1.05)
    assert cache.ttl("temp") == -2


def test_expired_key_not_in_keys(cache):
    cache.set("gone", "bye", ttl=1)
    cache.set("here", "yes")
    time.sleep(1.05)
    assert "gone" not in cache.keys()
    assert "here" in cache.keys()


# ------------------------------------------------------------------ #
# Thread safety                                                       #
# ------------------------------------------------------------------ #

def test_concurrent_writes(cache):
    errors = []

    def writer(n):
        try:
            for i in range(100):
                cache.set(f"key-{n}-{i}", str(i))
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=writer, args=(t,)) for t in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors
    assert cache.size() == 1000


def test_concurrent_reads_and_writes(cache):
    cache.set("shared", "initial")
    errors = []

    def reader():
        try:
            for _ in range(200):
                cache.get("shared")
        except Exception as e:
            errors.append(e)

    def writer():
        try:
            for i in range(200):
                cache.set("shared", str(i))
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=reader) for _ in range(5)]
    threads += [threading.Thread(target=writer) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors
