"""Timing and memory measurement harness shared by all algorithms.

Author: Momena Akhtar (455897) -- CS-251 DAA semester project, Topic T4, Group 07.

Measurement rules (from the project brief) and how they are met
---------------------------------------------------------------
* "Use a high-resolution monotonic timer"
      time.perf_counter_ns() -- monotonic, integer nanoseconds, no float rounding.
* "Repeat short experiments and report an aggregate such as median runtime"
      every algorithm is run ``repeats`` times (default 7) on the SAME input
      object; all raw run times are kept and the median is reported.
* "Exclude input-generation, file-loading ... from algorithm runtime"
      the graph is generated / loaded before this module is called; only the
      call ``algorithm(n, edges)`` lies between the two timer reads. Building
      the algorithm's own representation (Kruskal's sorted list, Prim's
      adjacency list or matrix) IS timed, because it is part of each
      algorithm's stated time bound.
* Fair conditions
      - gc.collect() before every run and the cyclic garbage collector disabled
        during the run (same policy as the standard ``timeit`` module), so a
        collection triggered by an earlier run cannot land inside a later one;
      - one untimed warm-up run first, so one-off costs (imports, first-call
        caches) are not charged to the first measured run;
      - memory is measured in a SEPARATE extra run under tracemalloc, because
        tracemalloc slows Python down several-fold and would distort timings.
* "Stating stopping limits"
      ``time_limit_s`` (default 60 s, proposal section 9). A pure-Python call
      cannot be interrupted safely, so the limit is applied between runs: once
      one run exceeds it, the remaining repeats and the memory run are skipped
      and the result is flagged ``timed_out``. run_experiments.py additionally
      skips all larger sizes of that (family, weights, algorithm) series.
"""

from __future__ import annotations

import gc
import os
import platform
import statistics
import sys
import time
import tracemalloc
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

from .graph import Edge, MSTResult

Algorithm = Callable[[int, list[Edge]], MSTResult]

DEFAULT_REPEATS = 7
DEFAULT_TIME_LIMIT_S = 60.0


@dataclass
class Measurement:
    """Everything measured for one algorithm on one input graph."""

    algorithm: str
    n: int
    m: int
    result: MSTResult                     # output of the last run (all runs are identical)
    run_times_ns: list[int] = field(default_factory=list)
    peak_memory_bytes: int | None = None  # None if not measured or skipped
    timed_out: bool = False

    @property
    def median_ns(self) -> float:
        return statistics.median(self.run_times_ns)

    @property
    def min_ns(self) -> int:
        return min(self.run_times_ns)

    @property
    def max_ns(self) -> int:
        return max(self.run_times_ns)


def time_once(algorithm: Algorithm, n: int, edges: list[Edge]) -> tuple[int, MSTResult]:
    """Run the algorithm once and return (elapsed nanoseconds, result)."""
    gc.collect()
    gc_was_enabled = gc.isenabled()
    gc.disable()
    try:
        start = time.perf_counter_ns()
        result = algorithm(n, edges)
        elapsed = time.perf_counter_ns() - start
    finally:
        if gc_was_enabled:
            gc.enable()
    return elapsed, result


def peak_memory(algorithm: Algorithm, n: int, edges: list[Edge]) -> int:
    """Peak bytes allocated by Python objects DURING the call (input not counted).

    The input edge list already exists before tracing starts, so this is the
    algorithm's auxiliary space plus its output, which is what the O(n + m) /
    O(n^2) space bounds in the analysis describe.
    """
    gc.collect()
    already_tracing = tracemalloc.is_tracing()
    if not already_tracing:
        tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        baseline, _ = tracemalloc.get_traced_memory()
        algorithm(n, edges)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        if not already_tracing:
            tracemalloc.stop()
    return peak - baseline


def measure(
    algorithm: Algorithm,
    n: int,
    edges: list[Edge],
    name: str | None = None,
    repeats: int = DEFAULT_REPEATS,
    warmup: bool = True,
    measure_memory: bool = True,
    time_limit_s: float = DEFAULT_TIME_LIMIT_S,
) -> Measurement:
    """Time ``algorithm(n, edges)`` ``repeats`` times and optionally measure peak memory."""
    if repeats < 1:
        raise ValueError("repeats must be >= 1")
    limit_ns = int(time_limit_s * 1e9)

    if warmup:
        elapsed, result = time_once(algorithm, n, edges)
        if elapsed > limit_ns:
            # Even the warm-up was too slow: keep it as the single (flagged) data point.
            return Measurement(name or result.algorithm, n, len(edges), result,
                               [elapsed], None, timed_out=True)

    times: list[int] = []
    timed_out = False
    for _ in range(repeats):
        elapsed, result = time_once(algorithm, n, edges)
        times.append(elapsed)
        if elapsed > limit_ns:
            timed_out = True
            break

    mem = None
    if measure_memory and not timed_out:
        mem = peak_memory(algorithm, n, edges)

    return Measurement(name or result.algorithm, n, len(edges), result, times, mem, timed_out)


def environment_info() -> dict[str, object]:
    """Machine / interpreter details that must be reported with every result set."""
    clock = time.get_clock_info("perf_counter")
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python_version": sys.version.split()[0],
        "python_implementation": platform.python_implementation(),
        "python_build": " ".join(platform.python_build()),
        "os": platform.platform(),
        "machine": platform.machine(),
        "cpu_model": _cpu_model(),
        "logical_cpus": os.cpu_count(),
        "total_ram_gib": _total_ram_gib(),
        "timer": "time.perf_counter_ns",
        "timer_implementation": clock.implementation,
        "timer_resolution_s": clock.resolution,
        "timer_monotonic": clock.monotonic,
    }


def _cpu_model() -> str:
    """Marketing name of the CPU, e.g. 'Intel(R) Core(TM) i7-1165G7 @ 2.80GHz'."""
    # Linux
    try:
        with open("/proc/cpuinfo") as fh:
            for line in fh:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    # Windows: platform.processor() only gives a family string there, so read
    # the model name from the registry (standard library, no extra packages).
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
                return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
        except OSError:
            pass
    # macOS
    if sys.platform == "darwin":
        try:
            import subprocess
            out = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"],
                                 capture_output=True, text=True, timeout=5).stdout.strip()
            if out:
                return out
        except (OSError, subprocess.SubprocessError):
            pass
    return platform.processor() or "unknown"


def _total_ram_gib() -> float | None:
    """Installed RAM in GiB, or None if it cannot be determined."""
    if sys.platform == "win32":
        # os.sysconf does not exist on Windows; ask the kernel directly.
        try:
            import ctypes

            class _MemoryStatusEx(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

            status = _MemoryStatusEx()
            status.dwLength = ctypes.sizeof(_MemoryStatusEx)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return round(status.ullTotalPhys / 2**30, 1)
        except (OSError, AttributeError):
            pass
        return None
    try:
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1)
    except (ValueError, OSError, AttributeError):
        return None


def format_ns(ns: float) -> str:
    """Human-readable duration, e.g. 1234567 -> '1.235 ms'."""
    for unit, scale in (("s", 1e9), ("ms", 1e6), ("us", 1e3)):
        if ns >= scale:
            return f"{ns / scale:.3f} {unit}"
    return f"{ns:.0f} ns"


def format_bytes(b: float) -> str:
    """Human-readable size, e.g. 2048 -> '2.0 KiB'."""
    for unit, scale in (("GiB", 2**30), ("MiB", 2**20), ("KiB", 2**10)):
        if b >= scale:
            return f"{b / scale:.1f} {unit}"
    return f"{b:.0f} B"
