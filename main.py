"""Fast Futoshiki solver.

Each cell keeps a bitmask of its possible values (bit v-1 set means value
v is still possible).  Propagation is queue driven: only cells whose
domain actually shrank in a way that can affect a neighbour are queued.

  * a cell reduced to one value removes that value from its row/column;
  * for an inequality a < b, b loses every value <= min(a) and a loses
    every value >= max(b) -- this is full arc consistency for the
    inequality, and because a trimmed cell is re-queued the bounds walk
    through chains of still-empty cells;
  * after the queue drains, each row/column whose domains changed is
    scanned for hidden singles (a value that fits in only one cell of
    the unit), naked pairs, and a value that fits nowhere (a
    contradiction).

Search branches on the open cell with the fewest remaining values
(ties broken by the number of inequality neighbours), copying the
domain list for each guess.
"""

import os
import sys

# Per-size structure cache: N -> (full_mask, peers, units, cell_unit_mask)
_STRUCT = {}

# Mask tables (domains are < 256 because N <= 8): table lookup beats
# method calls in the inner loops.
_POPCNT = [bin(i).count("1") for i in range(256)]
_LOWBIT = [i & -i for i in range(256)]
_BITLEN = [i.bit_length() for i in range(256)]


def _structure(n):
    got = _STRUCT.get(n)
    if got is not None:
        return got
    m = n * n
    full = (1 << n) - 1
    peers = []
    for i in range(m):
        r, c = divmod(i, n)
        ps = [r * n + cc for cc in range(n) if cc != c]
        ps += [rr * n + c for rr in range(n) if rr != r]
        peers.append(tuple(ps))
    units = []
    for r in range(n):
        units.append(tuple(r * n + c for c in range(n)))
    for c in range(n):
        units.append(tuple(r * n + c for r in range(n)))
    # Bitmask over the 2n units (rows then columns) each cell belongs to.
    cell_units = tuple((1 << (i // n)) | (1 << (n + i % n)) for i in range(m))
    got = (full, tuple(peers), tuple(units), cell_units)
    _STRUCT[n] = got
    return got


def solve_puzzle(n, givens, ineq):
    """givens: flat list of n*n ints (0 = empty).
    ineq: list of (a, b) flat cell indices meaning grid[a] < grid[b].
    Returns the flat list of solved values."""
    full, peers, units, cell_units = _structure(n)
    m = n * n

    # greater[a] = cells that must exceed a; smaller[b] = cells below b.
    greater = [[] for _ in range(m)]
    smaller = [[] for _ in range(m)]
    degree = [0] * m
    for a, b in ineq:
        greater[a].append(b)
        smaller[b].append(a)
        degree[a] += 1
        degree[b] += 1
    greater = [tuple(x) for x in greater]
    smaller = [tuple(x) for x in smaller]

    domains = [full] * m
    stack = []
    queued = bytearray(m)
    for i, v in enumerate(givens):
        if v:
            domains[i] = 1 << (v - 1)
            stack.append(i)
            queued[i] = 1
    for a, b in ineq:
        if not queued[a]:
            stack.append(a)
            queued[a] = 1
        if not queued[b]:
            stack.append(b)
            queued[b] = 1

    def propagate(dom, stack, dirty):
        """Drive domains to a fixpoint.  `dirty` is a bitmask of the
        row/column units whose hidden-single status may have changed
        since they were last scanned (all units at the root; just the
        branch cell's units for a child, whose parent was at a fixpoint
        and whose every later shrink re-dirties its own units)."""
        queued = bytearray(m)
        for i in stack:
            queued[i] = 1
        popcnt = _POPCNT
        lowbit = _LOWBIT
        bitlen = _BITLEN

        def shrink(i, keep):
            # Intersect dom[i] with keep; False on contradiction.
            # Queue i only if the shrink can affect a neighbour: it
            # became a singleton, its minimum rose, or its maximum
            # fell.  Every shrink dirties i's units either way.
            nonlocal dirty
            old = dom[i]
            new = old & keep
            if new == old:
                return True
            if not new:
                return False
            dom[i] = new
            dirty |= cell_units[i]
            if popcnt[new] == 1 or lowbit[new] != lowbit[old] \
                    or bitlen[new] != bitlen[old]:
                if not queued[i]:
                    stack.append(i)
                    queued[i] = 1
            return True

        while True:
            while stack:
                i = stack.pop()
                queued[i] = 0
                d = dom[i]
                if not d:
                    return False
                if popcnt[d] == 1:
                    # Singleton: remove its value from row and column.
                    keep = full ^ d
                    for p in peers[i]:
                        if dom[p] & d:
                            if not shrink(p, keep):
                                return False
                # Inequality bounds through this cell.
                gt = greater[i]
                if gt:
                    # neighbours above i must exceed min(i)
                    keep = full ^ ((1 << bitlen[lowbit[d]]) - 1)
                    for b in gt:
                        if dom[b] & ~keep:
                            if not shrink(b, keep):
                                return False
                sm = smaller[i]
                if sm:
                    # neighbours below i must stay under max(i)
                    keep = (1 << (bitlen[d] - 1)) - 1
                    for a in sm:
                        if dom[a] & ~keep:
                            if not shrink(a, keep):
                                return False
            if not dirty:
                return True
            # Queue drained: scan the dirty units for hidden singles.
            scan = dirty
            dirty = 0
            u = 0
            while scan:
                if scan & 1:
                    unit = units[u]
                    once = 0
                    twice = 0
                    pairs = []
                    naked = []
                    for i in unit:
                        d = dom[i]
                        twice |= once & d
                        once |= d
                        if popcnt[d] == 2:
                            if d in pairs:
                                if d not in naked:
                                    naked.append(d)
                            else:
                                pairs.append(d)
                    if once != full:
                        return False  # a value fits nowhere in this unit
                    # Naked pairs: two cells holding the same two values
                    # between them take both, so no other cell in the
                    # unit can hold either.
                    for pair in naked:
                        keep = full ^ pair
                        for i in unit:
                            if dom[i] != pair and dom[i] & pair:
                                if not shrink(i, keep):
                                    return False
                    singles = once & ~twice
                    while singles:
                        bit = lowbit[singles]
                        singles ^= bit
                        for i in unit:
                            if dom[i] & bit:
                                if dom[i] != bit:
                                    dom[i] = bit
                                    dirty |= cell_units[i]
                                    if not queued[i]:
                                        stack.append(i)
                                        queued[i] = 1
                                break
                scan >>= 1
                u += 1

    sys.setrecursionlimit(10000)

    def search(dom):
        # Pick the open cell with fewest values, most inequality links.
        best = -1
        best_cnt = n + 1
        best_deg = -1
        popcnt = _POPCNT
        for i in range(m):
            cnt = popcnt[dom[i]]
            if 1 < cnt < best_cnt or (cnt == best_cnt and cnt > 1
                                      and degree[i] > best_deg):
                best = i
                best_cnt = cnt
                best_deg = degree[i]
                if cnt == 2 and degree[i] >= 4:
                    break
        if best < 0:
            return dom
        d = dom[best]
        while d:
            bit = d & -d
            d ^= bit
            child = dom[:]
            child[best] = bit
            if propagate(child, [best], cell_units[best]):
                got = search(child)
                if got is not None:
                    return got
        return None

    if not propagate(domains, stack, (1 << (2 * n)) - 1):
        return [0] * m  # cannot happen: every puzzle has a solution
    solved = search(domains)
    return [d.bit_length() for d in solved]


def solve_text(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 0
    t = nums[pos]
    pos += 1
    out_lines = []
    for _ in range(t):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        m = n * n
        givens = nums[pos:pos + m]
        pos += m
        ineq = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            ineq.append((r1 * n + c1, r2 * n + c2))
        grid = solve_puzzle(n, givens, ineq)
        for r in range(n):
            out_lines.append(" ".join(map(str, grid[r * n:(r + 1) * n])))
    return "\n".join(out_lines) + "\n"


def main():
    in_dir = "/input"
    name = None
    try:
        for entry in os.listdir(in_dir):
            if entry.endswith(".in"):
                name = entry
                break
    except OSError:
        name = None
    if name is not None:
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
        result = solve_text(data)
        os.makedirs("/output", exist_ok=True)
        out_name = name[:-3] + ".out"
        with open(os.path.join("/output", out_name), "w") as fh:
            fh.write(result)
    else:
        # Local use: stdin -> stdout (the brief's sample command).
        data = sys.stdin.buffer.read()
        if data.strip():
            sys.stdout.write(solve_text(data))


if __name__ == "__main__":
    main()
