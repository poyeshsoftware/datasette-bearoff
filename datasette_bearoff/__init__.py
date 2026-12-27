"""Datasette SQL functions for single-player bear-off distributions."""
from bisect import bisect_left
from functools import lru_cache
import hashlib
from importlib.resources import files
import math
import re
import struct

from datasette import hookimpl

DIGEST = "6bebff61876d63e11282d9cdde29635e5808233749bd39a40f9cb4e29e36a502"
COUNT = re.compile(r"(?:[0-9]|1[0-5])")


@lru_cache(maxsize=1)
def _load():
    raw = files(__package__).joinpath("bear.bin").read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected bear.bin digest")
    offsets = {}
    i = 0
    while i < len(raw):
        key, size = struct.unpack_from("<IB", raw, i)
        offsets[key] = i + 4
        i += 5 + size * 8
    if len(offsets) != 54263 or i != len(raw):
        raise ValueError("Incomplete bear-off table")
    return raw, offsets


def _parse(text):
    if not isinstance(text, str) or len(text) > 96:
        return None
    cols = [s.strip() for s in text.split(",")]
    if len(cols) != 6 or not all(COUNT.fullmatch(s) for s in cols):
        return None
    values = tuple(map(int, cols))
    if not 1 <= sum(values) <= 15:
        return None
    return values


def _pips(side):
    return sum(i * n for i, n in enumerate(side, 1))


@lru_cache(maxsize=1024)
def _stats(side):
    raw, offsets = _load()
    key = sum(n << (4 * i) for i, n in enumerate(side))
    pos = offsets[key]
    p = struct.unpack_from(f"<{raw[pos]}d", raw, pos + 1)
    mean = math.fsum(i * v for i, v in enumerate(p, 1))
    # Sum from the nearer tail for stable quantiles near one.
    cumulative = []
    for i in range(1, len(p)):
        c = math.fsum(p[:i])
        cumulative.append(c if c < 0.5 else 1 - math.fsum(p[i:]))
    return mean, tuple(cumulative) + (1.0,)


def pips(text):
    side = _parse(text)
    return _pips(side) if side else None


def mean_turns(text):
    side = _parse(text)
    return _stats(side)[0] if side else None


def finish_by(text, turns):
    side = _parse(text)
    if side is None or not isinstance(turns, int) or turns < 0:
        return None
    if turns == 0:
        return 0.0
    cdf = _stats(side)[1]
    return cdf[min(turns, len(cdf)) - 1]


def quantile(text, probability):
    side = _parse(text)
    if side is None or not isinstance(probability, (int, float)) or not 0 < probability <= 1:
        return None
    cdf = _stats(side)[1]
    return len(cdf) if probability == 1 else bisect_left(cdf, probability) + 1


def positions():
    """Yield the six home counts for every valid nonempty layout."""
    for key in _load()[1]:
        yield tuple((key >> (4 * i)) & 15 for i in range(6))


@hookimpl
def prepare_connection(conn):
    for name, arity, function in (
        ("bo_pips", 1, pips),
        ("bo_mean_turns", 1, mean_turns),
        ("bo_finish_by", 2, finish_by),
        ("bo_quantile", 2, quantile),
    ):
        conn.create_function(name, arity, function, deterministic=True)
