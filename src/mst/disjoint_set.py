"""Disjoint-set (union-find) forest with union by rank and path compression.

Reference: Cormen, Leiserson, Rivest, Stein, *Introduction to Algorithms*,
4th ed., Chapter 19 ("Data Structures for Disjoint Sets").

Representation
--------------
parent[x]  parent of x in its tree; x is a root (set representative) iff parent[x] == x
rank[x]    upper bound on the height of the tree rooted at x (only meaningful for roots)

Both are plain Python lists of length n, so the structure uses Theta(n) space.

Cost
----
With both heuristics, any sequence of s operations on n elements runs in
O(s * alpha(n)) time, where alpha is the inverse Ackermann function
(alpha(n) <= 4 for every n that fits in memory). With union by rank alone a
root has rank <= floor(log2 n), so a single find is O(log n) in the worst case.
"""

from __future__ import annotations


class DisjointSet:
    __slots__ = ("parent", "rank", "find_steps")

    def __init__(self, n: int) -> None:
        # MAKE-SET for every element: each vertex starts in its own singleton set.
        self.parent: list[int] = list(range(n))
        self.rank: list[int] = [0] * n
        # Total number of parent pointers followed by find() -- an operation
        # count reported by the experiments (shows how flat the trees stay).
        self.find_steps: int = 0

    def find(self, x: int) -> int:
        """Return the representative (root) of the set containing x.

        Two-pass iterative version (no recursion, so no recursion-depth limit):
        pass 1 walks up to the root, pass 2 re-points every node on that path
        directly at the root (path compression).
        """
        parent = self.parent
        root = x
        while parent[root] != root:
            root = parent[root]
            self.find_steps += 1
        while parent[x] != root:
            next_x = parent[x]
            parent[x] = root
            x = next_x
        return root

    def union(self, x: int, y: int) -> bool:
        """Merge the sets containing x and y.

        Returns True if they were different sets (a merge happened) and False
        if x and y were already in the same set.
        """
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return False
        self.link(rx, ry)
        return True

    def link(self, rx: int, ry: int) -> None:
        """Union by rank of two *distinct roots*: the shallower tree goes under the deeper one.

        Rank only grows when two trees of equal rank are joined, which is why a
        root of rank r has at least 2^r nodes and every rank is <= log2 n.
        """
        rank = self.rank
        if rank[rx] < rank[ry]:
            self.parent[rx] = ry
        elif rank[rx] > rank[ry]:
            self.parent[ry] = rx
        else:
            self.parent[ry] = rx
            rank[rx] += 1
