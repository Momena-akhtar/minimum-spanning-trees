"""Minimum spanning tree project (CS-251 DAA, Topic T4, Group 07).

Package layout
--------------
graph          shared data model (Graph, MSTResult) and the plain-text input format
disjoint_set   union-find with union by rank and path compression
kruskal        Kruskal's algorithm (uses disjoint_set)
generators     seeded random / structured graph families for tests and experiments
timing         timing and memory measurement harness, environment capture
registry       name -> algorithm function table used by every command-line tool
"""
