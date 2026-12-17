"""Shared graph model and file format used by every algorithm in the project.

Problem model (proposal, section 2)
-----------------------------------
Input : an undirected graph G = (V, E) with n = |V| >= 1 vertices labelled
        0 .. n-1 and m = |E| edges, each edge (u, v, w) carrying a
        non-negative integer cost w.
Output: if G is connected, a set T of exactly n - 1 edges that connects every
        vertex and minimises the total cost sum(w for (u, v, w) in T).
        If G is disconnected this is reported (MSTResult.connected is False)
        and the minimum spanning *forest* is returned instead.

Every algorithm receives the graph as ``(n, edges)`` where ``edges`` is a list
of ``(u, v, w)`` tuples and must NOT modify that list, so that all algorithms
can be timed on exactly the same input object.

File format (plain text, whitespace separated)
----------------------------------------------
    # comment lines and blank lines are ignored
    n m
    u1 v1 w1
    u2 v2 w2
    ...            (exactly m edge lines)

Example: a triangle on 3 vertices

    3 3
    0 1 4
    1 2 2
    0 2 5
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

# An edge is (u, v, w): endpoints u, v in 0..n-1 and a non-negative integer cost w.
Edge = tuple[int, int, int]


class GraphFormatError(ValueError):
    """Raised when an input file or edge list does not match the problem model."""


@dataclass
class Graph:
    """An undirected weighted graph stored as an edge list."""

    n: int
    edges: list[Edge]
    name: str = ""

    @property
    def m(self) -> int:
        return len(self.edges)


@dataclass
class MSTResult:
    """Common output type returned by every MST algorithm in the project.

    Attributes
    ----------
    algorithm     name of the algorithm that produced the result
    n             number of vertices of the input graph
    edges         chosen edges, each as given in the input (u, v, w)
    total_weight  sum of the weights of ``edges``
    connected     True iff the input graph is connected, i.e. ``edges`` is a
                  spanning tree with exactly n - 1 edges. False means ``edges``
                  is a minimum spanning forest of the components.
    ops           algorithm-specific operation counters (for the experiments)
    """

    algorithm: str
    n: int
    edges: list[Edge]
    total_weight: int
    connected: bool
    ops: dict[str, int] = field(default_factory=dict)

    @property
    def components(self) -> int:
        """Number of connected components of the input graph.

        A spanning forest of a graph with c components has n - c edges.
        """
        return self.n - len(self.edges)


def validate_graph(n: int, edges: list[Edge]) -> None:
    """Check that (n, edges) satisfies the problem model; raise GraphFormatError if not."""
    if not isinstance(n, int) or n < 1:
        raise GraphFormatError(f"number of vertices must be an integer >= 1, got {n!r}")
    for i, edge in enumerate(edges):
        if len(edge) != 3:
            raise GraphFormatError(f"edge #{i} must be (u, v, w), got {edge!r}")
        u, v, w = edge
        if not (isinstance(u, int) and 0 <= u < n and isinstance(v, int) and 0 <= v < n):
            raise GraphFormatError(f"edge #{i} {edge!r}: endpoints must be in 0..{n - 1}")
        if not isinstance(w, int) or w < 0:
            raise GraphFormatError(f"edge #{i} {edge!r}: cost must be a non-negative integer")


def read_graph(path: str | Path) -> Graph:
    """Read a graph in the project's plain-text format and validate it."""
    path = Path(path)
    # (line number, whitespace-separated fields) for every non-comment line
    rows: list[tuple[int, list[str]]] = []
    with path.open() as fh:
        for line_no, raw in enumerate(fh, start=1):
            line = raw.split("#", 1)[0].strip()
            if line:
                rows.append((line_no, line.split()))

    if not rows:
        raise GraphFormatError(f"{path}: file is empty")
    header_line, header = rows[0]
    if len(header) != 2:
        raise GraphFormatError(f"{path}:{header_line}: header must be 'n m'")
    try:
        n, m = int(header[0]), int(header[1])
    except ValueError as exc:
        raise GraphFormatError(f"{path}:{header_line}: header must contain integers") from exc

    edge_rows = rows[1:]
    if len(edge_rows) != m:
        raise GraphFormatError(f"{path}: header declares m={m} edges but {len(edge_rows)} found")

    edges: list[Edge] = []
    for line_no, fields in edge_rows:
        if len(fields) != 3:
            raise GraphFormatError(f"{path}:{line_no}: expected 'u v w'")
        try:
            u, v, w = (int(x) for x in fields)
        except ValueError as exc:
            raise GraphFormatError(f"{path}:{line_no}: 'u v w' must be integers") from exc
        edges.append((u, v, w))

    validate_graph(n, edges)
    return Graph(n=n, edges=edges, name=path.stem)


def write_graph(graph: Graph, path: str | Path, comment: str | None = None) -> None:
    """Write a graph in the project's plain-text format."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as fh:
        if comment:
            for line in comment.splitlines():
                fh.write(f"# {line}\n")
        fh.write(f"{graph.n} {graph.m}\n")
        fh.writelines(f"{u} {v} {w}\n" for u, v, w in graph.edges)
