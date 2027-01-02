"""Reproducible read-only timings with a correctness and support check before each run."""

from __future__ import annotations

import argparse
import json
import math
import platform
import statistics
import time
from collections import deque

import numpy as np

import opensolids as osl

CASES = (
    ("obs:lt-cucrzr-lpbf-da", "k"),
    ("study:thiede19-cucrzr-plate", "k"),
    ("ref:al-6061-t6", "k"),
    ("ref:ofhc-rrr100", "k"),
)


def median_us(fn, n, times):
    samples = []
    for _ in range(times):
        start = time.perf_counter_ns()
        fn()
        samples.append((time.perf_counter_ns() - start) / n / 1000)
    return statistics.median(samples)


def measure(name, key, count, repeat, scalar):
    m = osl.get(name)
    f = m.curve(key)
    t = f._datasets[0].temperatures
    lo, hi = t[0], t[-1]
    x = np.linspace(lo, hi, count)
    mid = (lo + hi) * 0.5
    values = f(x)
    np.testing.assert_array_equal(values, m.value(key, x))
    subset = np.linspace(0, count - 1, num=min(count, 4097), dtype=int)
    y = values[subset]
    z = np.array([f(float(t)) for t in x[subset]])
    np.testing.assert_allclose(z, y, rtol=5e-12, atol=1e-18)
    for where in (math.nextafter(lo, 0), math.nextafter(hi, math.inf)):
        try:
            f(where)
        except osl.NoEstimateError:
            continue
        raise ValueError(f"Accepted a point outside support at {where}")
    inputs = x[np.linspace(0, count - 1, scalar, dtype=int)].tolist()

    def direct():
        for t in inputs:
            m.value(key, t)

    def repeated():
        for _ in range(scalar):
            f(mid)

    np.testing.assert_allclose(
        [f(t) for t in inputs], m.value(key, inputs), rtol=5e-12, atol=1e-18
    )
    return {
        "id": m.id,
        "key": key,
        "temperature_range_K": [lo, hi],
        "method": f._datasets[0].method,
        "max_sample_relative_difference": float(
            np.max(np.abs(y - z) / np.maximum(np.abs(y), 1e-30))
        ),
        "direct_scalar_us": median_us(direct, scalar, repeat),
        "prepared_repeated_us": median_us(repeated, scalar, repeat),
        "prepared_scalar_us": median_us(
            lambda: deque(map(f, inputs), maxlen=0), len(inputs), repeat
        ),
        "prepared_vector_ms": median_us(lambda: f(x), 1, repeat) / 1000,
        "vector_cells": len(x),
        "array_bytes_each": x.nbytes,
        "dataset_hashes": list(f.dataset_hashes),
    }


def benchmark(count=1_000_000, repeat=5, scalar=10_000):
    if count < 2 or repeat < 1 or scalar < 1 or scalar > count:
        raise ValueError("Require 1 <= scalar <= count, count >= 2 and repeat >= 1")
    osl.conditions()
    return {
        "opensolids": osl.__version__,
        "numpy": np.__version__,
        "platform": platform.system(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "repeats": repeat,
        "scalar_calls_per_run": scalar,
        "rows": [measure(name, key, count, repeat, scalar) for name, key in CASES],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=1_000_000)
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--scalar", type=int, default=10_000)
    print(json.dumps(benchmark(**vars(parser.parse_args())), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
