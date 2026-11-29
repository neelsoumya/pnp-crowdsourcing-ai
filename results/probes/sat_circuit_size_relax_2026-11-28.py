#!/usr/bin/env python3
"""Exact minimum circuit size via SAT (fan-in-2 gates), monotone vs general.

Usage:  python3 sat_circuit_size_relax_2026-11-28.py NV K MODE SMAX
  NV  = vertices, K = clique size, MODE = mono | full, SMAX = max gate count to try
  e.g.  python3 sat_circuit_size_relax_2026-11-28.py 4 3 mono 12

mono: gates are AND/OR only (no negation, no constants).
full: any binary gate with f(0,0)=0 (normal form); the target truth table is
      complemented if tt[0]==1 (same size in the full basis).
Gates are numbered n..n+s-1; the last gate is the output. Inputs are constants per row.
Requires: pip install python-sat

Validated 2026-11-28: MAJ3 mono=4, MAJ3 full=4, PARITY4 full=3, AND4 mono=3.
Results: CLIQUE_{3,4} (6 edge variables): monotone exact size 9 (UNSAT for s<=8, SAT at 9);
         general circuits: UNSAT for s<=6 (s=7,8 not decided within time limit); <=9 since mono circuit is a circuit.
Written to a NEW file; does not modify the seed probe formula_size_probe.py.
"""
import sys, itertools, time
from pysat.solvers import Cadical153


def solve(tt, n, s, mode):
    N = 1 << n
    cnt = [0]

    def nv():
        cnt[0] += 1
        return cnt[0]

    val = {}
    clauses = []
    sel = {}
    for g in range(n, n + s):
        for r in range(N):
            val[(g, r)] = nv()
        opts = []
        for a in range(g):
            for b in range(a + 1, g):
                v = nv()
                sel[(g, a, b)] = v
                opts.append(v)
        clauses.append(opts)
        for x, y in itertools.combinations(opts, 2):
            clauses.append([-x, -y])
    if mode == 'mono':
        ops = {g: nv() for g in range(n, n + s)}  # true = AND, false = OR
    else:
        fn = {(g, p): nv() for g in range(n, n + s) for p in range(3)}  # f(0,1), f(1,0), f(1,1)

    def lit(node, r):
        if node < n:
            return ('c', (r >> node) & 1)
        return ('v', val[(node, r)])

    for (g, a, b), sv in sel.items():
        for r in range(N):
            la, lb = lit(a, r), lit(b, r)
            out = val[(g, r)]
            for va in (0, 1):
                for vb in (0, 1):
                    base = [-sv]
                    if la[0] == 'c':
                        if la[1] != va:
                            continue
                    else:
                        base.append(-la[1] if va else la[1])
                    if lb[0] == 'c':
                        if lb[1] != vb:
                            continue
                    else:
                        base.append(-lb[1] if vb else lb[1])
                    if mode == 'mono':
                        if va & vb:
                            clauses.append(base + [out])
                        elif va | vb:  # out = 1 iff OR (ops false)
                            clauses.append(base + [-out, -ops[g]])
                            clauses.append(base + [out, ops[g]])
                        else:
                            clauses.append(base + [-out])
                    else:
                        if va == 0 and vb == 0:
                            clauses.append(base + [-out])
                        else:
                            p = {(0, 1): 0, (1, 0): 1, (1, 1): 2}[(va, vb)]
                            clauses.append(base + [-out, fn[(g, p)]])
                            clauses.append(base + [out, -fn[(g, p)]])
    for r in range(N):
        clauses.append([val[(n + s - 1, r)] if tt[r] else -val[(n + s - 1, r)]])
    sol = Cadical153(bootstrap_with=clauses)
    res = sol.solve()
    sol.delete()
    return res


def exact(tt, n, mode, smax=12):
    for s in range(1, smax + 1):
        t = time.time()
        r = solve(tt, n, s, mode)
        print(f"  size {s}: {'SAT' if r else 'UNSAT'} ({time.time()-t:.1f}s)", flush=True)
        if r:
            return s
    return None


def clique_tt(nv, k):
    edges = list(itertools.combinations(range(nv), 2))
    m = len(edges)
    idx = {e: i for i, e in enumerate(edges)}
    tt = []
    for r in range(1 << m):
        ok = 0
        for S in itertools.combinations(range(nv), k):
            if all((r >> idx[e]) & 1 for e in itertools.combinations(S, 2)):
                ok = 1
                break
        tt.append(ok)
    return tt, m


if __name__ == "__main__":
    nv_, k_, mode_, smax_ = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
    tt_, m_ = clique_tt(nv_, k_)
    if mode_ == 'full' and tt_[0] == 1:
        tt_ = [1 - x for x in tt_]
    print(f"CLIQUE_{k_},{nv_}: {m_} vars, mode={mode_}")
    print("exact size:", exact(tt_, m_, mode_, smax_))
