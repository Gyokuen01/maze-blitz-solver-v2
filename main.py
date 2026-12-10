"""64-Maze Blitz: fastest exact Python solver for a batch of 2D grid mazes.

Reads a batch from /input/<id>.in (grading mode) or from stdin (sample
check), writes one line per maze to /output/<id>.out (or stdout): the minimum
number of 4-directional steps from 'S' to 'E', or -1 if unreachable.

Strategy, chosen per maze by wall density (counted while parsing):
  * no walls at all: the answer is the Manhattan distance, O(1);
  * wall density below 0.30: a short bounded probe from 'E' (at most 256
    cells) answers at once when 'E' sits in a small pocket or 'S' is close,
    otherwise A* with the Manhattan heuristic and a deepest-first
    tie-break (its heuristic is updated incrementally, one divmod per pop);
  * denser mazes: bidirectional BFS, one layer per side per round
    (lockstep), two distance arrays over a wall-padded flat grid, so the
    inner loop needs no bounds checks. Lockstep keeps the first meeting
    the shortest path; expanding the smaller frontier instead can
    overestimate, so it is not used.

Parsing is kept in C where possible: rows are rejoined once, the row
separators become the padding walls with one bytes.replace, and walls are
counted with one bytes.count.
"""

import heapq
import os
import sys

WALL = 35  # ord('#')
DENSE = 0.30
PROBE_LIMIT = 256


def _astar(grid, w, s, e):
    """Exact A* with Manhattan heuristic; ties broken towards larger g."""
    n = len(grid)
    er, ec = divmod(e, w)
    gscore = [-1] * n
    gscore[s] = 0
    sr, sc = divmod(s, w)
    heap = [(abs(sr - er) + abs(sc - ec), 0, s)]
    push = heapq.heappush
    pop = heapq.heappop
    while heap:
        f, ng, u = pop(heap)
        g = -ng
        if u == e:
            return g
        if g != gscore[u]:
            continue
        g1 = g + 1
        h = f - g
        r, c = divmod(u, w)
        v = u - 1
        if grid[v] != WALL and (gscore[v] < 0 or g1 < gscore[v]):
            gscore[v] = g1
            push(heap, (g1 + h + (1 if c <= ec else -1), -g1, v))
        v = u + 1
        if grid[v] != WALL and (gscore[v] < 0 or g1 < gscore[v]):
            gscore[v] = g1
            push(heap, (g1 + h + (1 if c >= ec else -1), -g1, v))
        v = u - w
        if grid[v] != WALL and (gscore[v] < 0 or g1 < gscore[v]):
            gscore[v] = g1
            push(heap, (g1 + h + (1 if r <= er else -1), -g1, v))
        v = u + w
        if grid[v] != WALL and (gscore[v] < 0 or g1 < gscore[v]):
            gscore[v] = g1
            push(heap, (g1 + h + (1 if r >= er else -1), -g1, v))
    return -1


def _bidir(grid, w, s, e):
    """Bidirectional BFS, one layer per side per round (lockstep)."""
    n = len(grid)
    ds = [-1] * n
    dt = [-1] * n
    ds[s] = 0
    dt[e] = 0
    cs = [s]
    ct = [e]
    d = 0
    while cs and ct:
        d += 1
        nxt = []
        ap = nxt.append
        for u in cs:
            v = u - 1
            if grid[v] != WALL and ds[v] < 0:
                if dt[v] >= 0:
                    return d + dt[v]
                ds[v] = d
                ap(v)
            v = u + 1
            if grid[v] != WALL and ds[v] < 0:
                if dt[v] >= 0:
                    return d + dt[v]
                ds[v] = d
                ap(v)
            v = u - w
            if grid[v] != WALL and ds[v] < 0:
                if dt[v] >= 0:
                    return d + dt[v]
                ds[v] = d
                ap(v)
            v = u + w
            if grid[v] != WALL and ds[v] < 0:
                if dt[v] >= 0:
                    return d + dt[v]
                ds[v] = d
                ap(v)
        cs = nxt
        if not cs:
            break
        nxt = []
        ap = nxt.append
        for u in ct:
            v = u - 1
            if grid[v] != WALL and dt[v] < 0:
                if ds[v] >= 0:
                    return d + ds[v]
                dt[v] = d
                ap(v)
            v = u + 1
            if grid[v] != WALL and dt[v] < 0:
                if ds[v] >= 0:
                    return d + ds[v]
                dt[v] = d
                ap(v)
            v = u - w
            if grid[v] != WALL and dt[v] < 0:
                if ds[v] >= 0:
                    return d + ds[v]
                dt[v] = d
                ap(v)
            v = u + w
            if grid[v] != WALL and dt[v] < 0:
                if ds[v] >= 0:
                    return d + ds[v]
                dt[v] = d
                ap(v)
        ct = nxt
    return -1


def _probe(grid, w, s, e, limit):
    """Bounded BFS from 'E'. Returns the exact distance if 'S' is found,
    -1 if 'E''s whole component is explored within the limit, else None."""
    vis = bytearray(len(grid))
    vis[e] = 1
    cur = [e]
    d = 0
    cnt = 1
    while cur:
        d += 1
        nxt = []
        ap = nxt.append
        for u in cur:
            v = u - 1
            if grid[v] != WALL and not vis[v]:
                if v == s:
                    return d
                vis[v] = 1
                ap(v)
                cnt += 1
                if cnt >= limit:
                    return None
            v = u + 1
            if grid[v] != WALL and not vis[v]:
                if v == s:
                    return d
                vis[v] = 1
                ap(v)
                cnt += 1
                if cnt >= limit:
                    return None
            v = u - w
            if grid[v] != WALL and not vis[v]:
                if v == s:
                    return d
                vis[v] = 1
                ap(v)
                cnt += 1
                if cnt >= limit:
                    return None
            v = u + w
            if grid[v] != WALL and not vis[v]:
                if v == s:
                    return d
                vis[v] = 1
                ap(v)
                cnt += 1
                if cnt >= limit:
                    return None
        cur = nxt
    return -1


def _solve_one(grid, w, s, e, nwalls, ncells):
    if nwalls == 0:
        return abs(s // w - e // w) + abs(s % w - e % w)
    if nwalls / ncells < DENSE:
        found = _probe(grid, w, s, e, PROBE_LIMIT)
        if found is not None:
            return found
        return _astar(grid, w, s, e)
    return _bidir(grid, w, s, e)


def solve(data):
    lines = data.split(b'\n')
    t = int(lines[0])
    pos = 1
    answers = []
    for _ in range(t):
        r, c = map(int, lines[pos].split())
        pos += 1
        rows = lines[pos:pos + r]
        pos += r
        w = c + 2
        pad = b'#' * w
        block = b'\n'.join(rows)
        nwalls = block.count(WALL)
        grid = pad + b'#' + block.replace(b'\n', b'##') + b'#' + pad
        s = grid.find(b'S')
        e = grid.find(b'E')
        answers.append(str(_solve_one(grid, w, s, e, nwalls, r * c)))
    return ('\n'.join(answers) + '\n').encode() if answers else b''


def main():
    try:
        names = os.listdir('/input')
    except OSError:
        names = []
    if names:
        name = names[0]
        with open('/input/' + name, 'rb') as f:
            data = f.read()
        out = solve(data)
        os.makedirs('/output', exist_ok=True)
        base = name[:-3] if name.endswith('.in') else name
        with open('/output/' + base + '.out', 'wb') as f:
            f.write(out)
    else:
        data = sys.stdin.buffer.read()
        if data:
            sys.stdout.buffer.write(solve(data))


if __name__ == '__main__':
    main()
