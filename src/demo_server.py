#!/usr/bin/env python3
"""Serve the demo page and run the algorithms live for it.

Maps: each play reads the case-study CSV files again and runs Prim and Kruskal on them.
Sparse vs dense: each press of Run makes new random graphs and times the real functions from
src/mst/ on them, once each and one after another. Only this computer can reach the server.

Usage
-----
    python src/demo_server.py               # opens the page; Ctrl+C stops it
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import random
import threading
import time
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Iterator
from urllib.parse import parse_qs, urlparse

from build_demo import SIZES, campus, kruskal_steps, prim_steps
from mst.generators import make_graph
from mst.registry import ALGORITHMS

DEMO = Path(__file__).resolve().parent.parent / "demo"
one_at_a_time = threading.Lock()    # two runs at once would spoil each other's times


def stay_on_one_fast_core() -> None:
    """Keep this thread on one of the fastest cores, so every algorithm is timed on the same one.

    Laptops mix fast and slow cores, and being moved between them can change a time by half.
    Linux only; elsewhere the system decides.
    """
    try:
        speed = {c: int(Path(f"/sys/devices/system/cpu/cpu{c}/cpufreq/cpuinfo_max_freq").read_text())
                 for c in os.sched_getaffinity(0)}
        os.sched_setaffinity(0, {max(speed, key=lambda c: (speed[c], c))})
    except (AttributeError, OSError, ValueError):
        pass


def experiment(n: int, seed: int) -> Iterator[dict]:
    """Yield one event before and after every piece of work."""
    for family in ("sparse", "dense"):
        yield {"event": "generate", "family": family}
        graph = make_graph(family, n, seed)
        yield {"event": "graph", "family": family, "m": graph.m}
        totals = set()
        for name, algorithm in ALGORITHMS.items():
            yield {"event": "start", "family": family, "algorithm": name}
            gc.collect()
            gc.disable()
            try:
                begin = time.perf_counter_ns()
                result = algorithm(graph.n, graph.edges)
                elapsed = time.perf_counter_ns() - begin
            finally:
                gc.enable()
            totals.add(result.total_weight)
            yield {"event": "done", "family": family, "algorithm": name, "ms": elapsed / 1e6, "ops": result.ops}
        yield {"event": "checked", "family": family, "agree": len(totals) == 1, "total": result.total_weight}


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self) -> None:
        url = urlparse(self.path)
        if url.path == "/campus":
            return self.send_campus(parse_qs(url.query))
        if url.path != "/run":
            return super().do_GET()
        size = parse_qs(url.query).get("n", [""])[0]
        if size not in map(str, SIZES):
            return self.send_error(400, f"n must be one of {SIZES}")
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            with one_at_a_time:
                stay_on_one_fast_core()
                for event in experiment(int(size), random.randrange(10**6)):
                    self.wfile.write(json.dumps(event).encode() + b"\n")
                    self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass                        # the page was closed or reloaded

    def send_campus(self, query: dict) -> None:
        lengths, start = query.get("lengths", [""])[0], query.get("start", [""])[0]
        n, edges = campus("routed" if lengths == "routed" else "straight")
        if lengths not in ("straight", "routed") or start not in map(str, range(n)):
            return self.send_error(400, "unknown lengths or start")
        body = json.dumps({"edges": edges, "prim": prim_steps(n, edges, int(start)), "kruskal": kruskal_steps(n, edges)})
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args) -> None:
        pass


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", type=int, default=8123)
    p.add_argument("--no-browser", action="store_true")
    args = p.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, directory=str(DEMO)))
    server.daemon_threads = True
    url = f"http://127.0.0.1:{args.port}/"
    print(f"Demo running at {url}  (Ctrl+C to stop)")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
