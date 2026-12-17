"""Solutions de référence et générateurs de tests.

SPOILERS : ce fichier contient une solution pour chaque exo. Ne pas ouvrir.
"""
import ast
import heapq
from collections import Counter, deque

EXERCISES = {}


def exercise(name, funcs, forbidden=(), alts=None, timeout=15.0,
             required=None, student=None, parse=None, show=None):
    """Déclare un exo : fonctions de référence, interprétations alternatives
    (pour écarter les tests ambigus) et générateur de tests.

    required : noms que le rendu doit définir (par défaut les clés de funcs).
    student  : fname -> fabrique(module) quand le test n'appelle pas directement
               une fonction du rendu (classes, aller-retour…).
    parse    : lit un exemple de l'énoncé -> (fname, args).
    show     : fname -> fonction qui affiche l'appel d'un test raté.
    """
    def deco(gen):
        EXERCISES[name] = {
            "name": name, "funcs": funcs, "gen": gen,
            "forbidden": list(forbidden), "alts": alts or [], "timeout": timeout,
            "required": list(required or funcs), "student": student or {},
            "parse": parse, "show": show or {},
        }
        return gen
    return deco


# ==========================================================================
# Outils de génération
# ==========================================================================

def runs(rng, alphabet, nruns, maxrun):
    """Chaîne faite de `nruns` blocs de caractères répétés, blocs voisins différents."""
    out, prev = [], None
    for _ in range(nruns):
        c = rng.choice(alphabet)
        while c == prev and len(alphabet) > 1:
            c = rng.choice(alphabet)
        out.append(c * rng.randint(1, maxrun))
        prev = c
    return "".join(out)


def rand_str(rng, alphabet, lo, hi):
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(lo, hi)))


def sorted_list(rng, n, lo, hi):
    return sorted(rng.randint(lo, hi) for _ in range(n))


# ==========================================================================
# RANG 5
# ==========================================================================

def r_compress(s):
    out, i = [], 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]:
            j += 1
        out.append(s[i] + (str(j - i) if j - i > 1 else ""))
        i = j
    return "".join(out)


def r_decompress(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        i += 1
        j = i
        while j < len(s) and s[j].isdigit():
            j += 1
        out.append(c * (int(s[i:j]) if j > i else 1))
        i = j
    return "".join(out)


@exercise("compress_decompress", {"compress": r_compress, "decompress": r_decompress})
def g_compress_decompress(rng):
    for s in ["", "a", "ab", "aa", "abc", "aaaaaaaaa", "aaaaaaaaaa", "a" * 12, "a" * 100,
              "abababab", "aabbaa", "Aa", "a b", "z" * 35]:
        yield "compress", (s,), "cas limite"
    for s in ["", "a", "a2", "a1", "a1b1", "abc", "a10", "a12", "a10b", "z100", "a2b3c4", "x9y10", "b25a3"]:
        yield "decompress", (s,), "cas limite"
    yield "compress", (runs(rng, "abcdef", 400, 60),), "perf"
    yield "decompress", (r_compress(runs(rng, "abcdef", 400, 60)),), "perf"
    while True:
        s = runs(rng, "abcxyzAB .", rng.randint(1, 8), rng.choice([3, 12, 30]))
        if rng.random() < 0.5:
            yield "compress", (s,)
        else:
            yield "decompress", (r_compress(s),)


def _nebular(action, data, explicit_one):
    if action not in ("compress", "decompress"):
        return "Error"
    if data == "":
        return ""
    if action == "decompress":
        return r_decompress(data)
    out, i = [], 0
    while i < len(data):
        j = i
        while j < len(data) and data[j] == data[i] and j - i < 9:
            j += 1
        n = j - i
        tail_chunk = n == 1 and i > 0 and data[i - 1] == data[i]
        out.append(data[i] + (str(n) if n > 1 or (explicit_one and tail_chunk) else ""))
        i = j
    return "".join(out)


def r_nebular(action, data):
    return _nebular(action, data, False)


@exercise("nebular_compressor", {"nebular_compressor": r_nebular},
          alts=[{"nebular_compressor": lambda a, d: _nebular(a, d, True)}])
def g_nebular(rng):
    for s in ["a", "ab", "aa", "a" * 9, "a" * 18, "a" * 27, "a" * 12, "a" * 25, "ab" * 6, "aaabbb", "Zz"]:
        yield "nebular_compressor", ("compress", s), "cas limite"
    for s in ["a", "a2", "a9", "a9a9", "a9a3", "abc", "a2b3c4"]:
        yield "nebular_compressor", ("decompress", s), "cas limite"
    for action in ["Compress", "COMPRESS", "zip", "decompres", " compress", "compress "]:
        yield "nebular_compressor", (action, "aab"), "action invalide"
    yield "nebular_compressor", ("compress", runs(rng, "abcd", 400, 40)), "perf"
    while True:
        s = runs(rng, "abcxyzAB", rng.randint(1, 7), rng.choice([4, 12, 30]))
        if rng.random() < 0.5:
            yield "nebular_compressor", ("compress", s)
        else:
            yield "nebular_compressor", ("decompress", r_nebular("compress", s))


def r_spiral(n):
    grid = [[0] * n for _ in range(n)]
    dirs = [(0, 1), (1, 0), (0, -1), (-1, 0)]
    r = c = d = 0
    for v in range(1, n * n + 1):
        grid[r][c] = v
        nr, nc = r + dirs[d][0], c + dirs[d][1]
        if not (0 <= nr < n and 0 <= nc < n and grid[nr][nc] == 0):
            d = (d + 1) % 4
            nr, nc = r + dirs[d][0], c + dirs[d][1]
        r, c = nr, nc
    return grid


@exercise("spiral_matrix", {"generate_spiral": r_spiral})
def g_spiral(rng):
    for n in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 20, 25, 31, 50]:
        yield "generate_spiral", (n,), "taille"
    yield "generate_spiral", (120,), "perf"


def r_cycle(graph):
    color = {}
    for start in graph:
        if color.get(start):
            continue
        color[start] = 1
        stack = [(start, iter(graph.get(start, [])))]
        while stack:
            node, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                color[node] = 2
                stack.pop()
                continue
            state = color.get(nxt, 0)
            if state == 1:
                return True
            if state == 0:
                color[nxt] = 1
                stack.append((nxt, iter(graph.get(nxt, []))))
    return False


def rand_dag(rng, n, p):
    labels = rng.sample(range(0, 3 * n + 3), n)
    order = labels[:]
    rng.shuffle(order)
    graph = {}
    for i, u in enumerate(order):
        graph[u] = [v for v in order[i + 1:] if rng.random() < p]
    keys = list(graph)
    rng.shuffle(keys)
    return {k: graph[k] for k in keys}, order


@exercise("graph_cycle_detector", {"graph_cycle_detector": r_cycle},
          forbidden=["graphlib.TopologicalSorter"])
def g_cycle(rng):
    fixed = [
        {0: []}, {0: [0]}, {0: [1], 1: [0]}, {0: [1], 1: []},
        {0: [1, 2], 1: [2], 2: []},
        {0: [1], 1: [2], 2: [3], 3: [1]},
        {0: [1], 1: [], 2: [3], 3: [2]},
        {0: [1], 1: [], 2: [3], 3: []},
        {5: [3], 3: [1], 1: []},
        {0: [99]}, {0: [1, 1], 1: []}, {0: [], 1: [], 2: []},
        {0: [1], 1: [2], 2: [3], 3: [4], 4: [0]},
        {1: [2], 2: [3], 3: [], 4: [4]},
    ]
    for g in fixed:
        yield "graph_cycle_detector", (g,), "cas limite"
    big, order = rand_dag(rng, 250, 0.08)
    yield "graph_cycle_detector", (big,), "perf"
    big2 = {k: list(v) for k, v in big.items()}
    big2[order[-1]].append(order[0])
    yield "graph_cycle_detector", (big2,), "perf"
    while True:
        n = rng.randint(1, 10)
        g, order = rand_dag(rng, n, rng.choice([0.2, 0.4, 0.6]))
        roll = rng.random()
        if roll < 0.45 and n >= 2:
            i, j = sorted(rng.sample(range(n), 2))
            g[order[j]].append(order[i])
        elif roll < 0.55:
            u = rng.choice(order)
            g[u].append(u)
        elif roll < 0.65:
            g[rng.choice(order)].append(1000 + rng.randint(0, 5))
        if rng.random() < 0.15:
            u = rng.choice(order)
            g[u] = g[u] + g[u]
        yield "graph_cycle_detector", (g,)


def _rooms(meetings, free, key, earliest):
    ms = sorted(meetings, key=key)
    rooms = []
    for m in ms:
        candidates = [i for i, r in enumerate(rooms) if free(r[-1][1], m[0])]
        if candidates:
            i = min(candidates, key=lambda k: (rooms[k][-1][1], k)) if earliest else candidates[0]
            rooms[i].append(list(m))
        else:
            rooms.append([list(m)])
    return {"rooms_needed": len(rooms), "room_assignments": {i: r for i, r in enumerate(rooms)}}


def r_rooms(meetings):
    return _rooms(meetings, lambda end, start: end <= start, lambda m: m[0], False)


@exercise("room_scheduler", {"room_scheduler": r_rooms}, alts=[
    {"room_scheduler": lambda m: _rooms(m, lambda e, s: e < s, lambda x: x[0], False)},
    {"room_scheduler": lambda m: _rooms(m, lambda e, s: e <= s, lambda x: (x[0], x[1]), False)},
    {"room_scheduler": lambda m: _rooms(m, lambda e, s: e <= s, lambda x: x[0], True)},
])
def g_rooms(rng):
    fixed = [
        [[1, 2]], [[0, 10], [5, 15], [12, 20]], [[0, 10], [5, 15], [11, 20]],
        [[1, 5], [2, 6], [3, 7], [4, 8]], [[0, 100], [10, 20], [30, 40], [50, 60]],
        [[7, 10], [2, 4]], [[15, 20], [5, 10], [0, 30]], [[0, 5], [6, 8], [9, 12]],
        [[0, 10], [1, 11], [2, 12], [11, 13]],
    ]
    for m in fixed:
        yield "room_scheduler", (m,), "cas limite"
    while True:
        n = rng.randint(1, 9)
        starts = rng.sample(range(0, 60), n)
        yield "room_scheduler", ([[s, s + rng.randint(1, 25)] for s in starts],)


def r_islands(matrix):
    if not matrix:
        return 0
    seen = set()
    count = 0
    for r in range(len(matrix)):
        for c in range(len(matrix[r])):
            if matrix[r][c] == "1" and (r, c) not in seen:
                count += 1
                seen.add((r, c))
                q = deque([(r, c)])
                while q:
                    x, y = q.popleft()
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = x + dx, y + dy
                        if (0 <= nx < len(matrix) and 0 <= ny < len(matrix[nx])
                                and matrix[nx][ny] == "1" and (nx, ny) not in seen):
                            seen.add((nx, ny))
                            q.append((nx, ny))
    return count


def rand_grid(rng, h, w, p):
    return [["1" if rng.random() < p else "0" for _ in range(w)] for _ in range(h)]


@exercise("island_matrix_counter", {"island_matrix_counter": r_islands})
def g_islands(rng):
    fixed = [
        [[]], [["0"]], [["1"]], [["1", "1"]], [["1"], ["1"]], [["1", "0", "1"]],
        [["1"], ["0"], ["1"]], [["1", "0"], ["0", "1"]],
        [["1", "0", "1", "0"], ["0", "1", "0", "1"], ["1", "0", "1", "0"]],
        [["1"] * 6 for _ in range(4)], [["0"] * 5 for _ in range(3)],
        [["1", "1", "1"], ["1", "0", "1"], ["1", "1", "1"]],
        [["1", "0", "1"], ["1", "0", "1"], ["1", "1", "1"]],
        [["1", "1", "0", "1", "1"], ["0", "1", "0", "1", "0"], ["0", "1", "1", "1", "0"]],
    ]
    for m in fixed:
        yield "island_matrix_counter", (m,), "cas limite"
    yield "island_matrix_counter", (rand_grid(rng, 40, 40, 0.5),), "perf"
    yield "island_matrix_counter", ([["1"] * 25 for _ in range(25)],), "perf"
    while True:
        yield "island_matrix_counter", (rand_grid(rng, rng.randint(1, 10), rng.randint(1, 10),
                                                  rng.choice([0.25, 0.45, 0.6])),)


PRISM_DIRS = [((0, 1), "H"), ((0, -1), "H-"), ((1, 0), "V"), ((-1, 0), "V-"),
              ((1, 1), "D1"), ((-1, -1), "D1-"), ((1, -1), "D2"), ((-1, 1), "D2-")]


def r_prism(grid, pattern):
    if not grid or not pattern:
        return []
    out = []
    for r in range(len(grid)):
        for c in range(len(grid[r])):
            for (dr, dc), code in PRISM_DIRS:
                ok = True
                for k, ch in enumerate(pattern):
                    nr, nc = r + k * dr, c + k * dc
                    if not (0 <= nr < len(grid) and 0 <= nc < len(grid[nr])) or grid[nr][nc] != ch:
                        ok = False
                        break
                if ok:
                    out.append((r, c, code))
    return out


@exercise("prism_detector", {"prism_detector": r_prism},
          alts=[{"prism_detector": lambda g, p: sorted(r_prism(g, p))}])
def g_prism(rng):
    fixed = [
        (["CAT"], ""), (["ABC"], "ABCD"), (["AB"], "BA"), (["AB", "CD"], "AD"),
        (["AB", "CD"], "DA"), (["AB", "CD"], "BC"), (["AB", "CD"], "CB"),
        (["ABC"], "ABC"), (["ABC"], "CBA"), (["A", "B", "C"], "ABC"), (["A", "B", "C"], "CBA"),
        (["XYZ", "XYZ"], "XX"), (["HELLO", "WORLD"], "OR"), (["CAT", "DOG"], "BIRD"),
    ]
    for g, p in fixed:
        yield "prism_detector", (g, p), "cas limite"
    while True:
        h, w = rng.randint(1, 6), rng.randint(1, 7)
        alpha = rng.choice(["AB", "ABC", "ABCD"])
        grid = ["".join(rng.choice(alpha) for _ in range(w)) for _ in range(h)]
        yield "prism_detector", (grid, rand_str(rng, alpha, 2, 4))


def r_ladder(start, end, sentence):
    words = set(sentence)
    if end not in words:
        return 0
    letters = set("".join(words) + start)
    q = deque([(start, 1)])
    seen = {start}
    while q:
        word, dist = q.popleft()
        if word == end:
            return dist
        for i in range(len(word)):
            for ch in letters:
                cand = word[:i] + ch + word[i + 1:]
                if cand in words and cand not in seen:
                    seen.add(cand)
                    q.append((cand, dist + 1))
    return 0


@exercise("word_ladder", {"word_ladder": r_ladder})
def g_ladder(rng):
    fixed = [
        ("a", "c", ["a", "b", "c"]), ("hot", "dog", ["hot", "dog"]), ("hit", "hot", ["hot"]),
        ("hit", "hot", []), ("hit", "cog", ["hot", "dot", "dog", "cog", "hog"]),
        ("abc", "abd", ["abd"]), ("aaa", "bbb", ["aab", "abb", "bbb"]),
        ("aaa", "bbb", ["baa", "bba", "aab", "abb", "bbb"]), ("lost", "cost", ["most", "fist", "lost", "cost"]),
        ("red", "tax", ["ted", "tex", "red", "tax", "tad", "den", "rex", "pee"]),
        ("hit", "hot", ["hot", "hitt", "h"]),
    ]
    for s, e, w in fixed:
        yield "word_ladder", (s, e, w), "cas limite"
    import itertools
    dense = ["".join(p) for p in itertools.product("abc", repeat=3)]
    yield "word_ladder", ("aaa", "zzz", dense + ["zzz"]), "perf"
    pool = sorted({rand_str(rng, "abcdef", 4, 4) for _ in range(900)})
    start, end = rng.sample(pool, 2)
    yield "word_ladder", (start, end, pool), "perf"
    while True:
        alpha = rng.choice(["abc", "abcd"])
        length = rng.choice([2, 3, 3, 4])
        words = sorted({rand_str(rng, alpha, length, length) for _ in range(rng.randint(2, 18))})
        start = rand_str(rng, alpha, length, length)
        end = rng.choice(words) if rng.random() < 0.85 else rand_str(rng, alpha, length, length)
        if start == end:
            continue
        rng.shuffle(words)
        yield "word_ladder", (start, end, words)


# ==========================================================================
# RANG 4
# ==========================================================================

def r_rotation(arr1, arr2):
    if len(arr1) != len(arr2):
        return False
    n = len(arr1)
    return n == 0 or any(arr1[k:] + arr1[:k] == arr2 for k in range(n))


@exercise("array_rotation_detector", {"array_rotation_detector": r_rotation},
          forbidden=["collections.deque.rotate()"])
def g_rotation(rng):
    fixed = [([1], [1]), ([1], [2]), ([1], []), ([], [1]), ([1, 2], [2, 1]), ([1, 1, 2], [1, 2, 1]),
             ([1, 1, 2], [1, 2, 2]), ([1, 2, 3], [1, 2, 3]), ([1, 2, 1, 2], [2, 1, 2, 1]),
             ([1, 2, 3, 4], [3, 4, 2, 1]), ([0, 0, 0], [0, 0, 0])]
    for a, b in fixed:
        yield "array_rotation_detector", (a, b), "cas limite"
    big = [rng.randint(0, 9) for _ in range(800)]
    yield "array_rotation_detector", (big, big[333:] + big[:333]), "perf"
    while True:
        a = [rng.randint(0, 4) for _ in range(rng.randint(1, 8))]
        roll = rng.random()
        if roll < 0.5:
            k = rng.randrange(len(a))
            b = a[k:] + a[:k]
        elif roll < 0.75:
            b = a[:]
            rng.shuffle(b)
        elif roll < 0.9:
            b = a[:]
            b[rng.randrange(len(b))] += 1
        else:
            b = a + [rng.randint(0, 4)]
        yield "array_rotation_detector", (a, b)


def r_constellation(stars, dim):
    grid = [["."] * dim for _ in range(dim)]
    for r, c in stars:
        if 0 <= r < dim and 0 <= c < dim:
            grid[r][c] = "*"
    return ["".join(row) for row in grid]


@exercise("constellation_mapper", {"constellation_mapper": r_constellation})
def g_constellation(rng):
    fixed = [([], 0), ([(0, 0)], 1), ([(0, 0)], 0), ([(-1, 0), (0, -1)], 2), ([(-1, -1)], 3),
             ([(0, 2), (2, 0)], 3), ([(3, 3)], 3), ([(0, 0), (0, 0), (0, 0)], 1), ([(2, 1)], 4)]
    for s, d in fixed:
        yield "constellation_mapper", (s, d), "cas limite"
    while True:
        dim = rng.randint(1, 7)
        stars = [(rng.randint(-2, dim + 1), rng.randint(-2, dim + 1)) for _ in range(rng.randint(0, 10))]
        yield "constellation_mapper", (stars, dim)


def r_intersection(lists):
    if not lists:
        return []
    common = set(lists[0])
    for lst in lists[1:]:
        common &= set(lst)
    return sorted(common)


@exercise("list_intersection_finder", {"list_intersection_finder": r_intersection})
def g_intersection(rng):
    fixed = [[[]], [[], []], [[1, 1, 1]], [[1, 2], [1, 2]], [[1, 2], [2, 3], [3, 4]],
             [[-3, -1, 0, 2], [-3, 0, 5]], [[1, 2, 3], [1, 2, 3], []], [[2, 2, 2], [2]]]
    for ls in fixed:
        yield "list_intersection_finder", (ls,), "cas limite"
    while True:
        k = rng.randint(1, 5)
        hi = rng.choice([5, 10, 20])
        lists = [sorted_list(rng, rng.randint(0 if rng.random() < 0.1 else 1, 10), -3, hi) for _ in range(k)]
        yield "list_intersection_finder", (lists,)


def r_merge(lists):
    return sorted(x for lst in lists for x in lst)


@exercise("merge_sorted_lists", {"merge_sorted_lists": r_merge},
          forbidden=["sorted()", ".sort()", "heapq.merge()"])
def g_merge(rng):
    fixed = [[], [[], [], []], [[1, 2, 3]], [[1], []], [[0, 0], [0], [0, 0, 0]],
             [[-10, -5], [-7, -6, 100]], [[1, 2, 3], [4, 5, 6], [7, 8, 9]], [[9], [8], [7], [6]]]
    for ls in fixed:
        yield "merge_sorted_lists", (ls,), "cas limite"
    yield "merge_sorted_lists", ([sorted_list(rng, 600, -10000, 10000) for _ in range(25)],), "perf"
    while True:
        lists = [sorted_list(rng, rng.randint(0, 7), -20, 20) for _ in range(rng.randint(1, 6))]
        yield "merge_sorted_lists", (lists,)


def r_palindrome(s):
    n = len(s)
    if n <= 1:
        return 0
    pal = [[False] * n for _ in range(n)]
    cuts = [0] * n
    for j in range(n):
        best = j
        for i in range(j + 1):
            if s[i] == s[j] and (j - i < 2 or pal[i + 1][j - 1]):
                pal[i][j] = True
                best = 0 if i == 0 else min(best, cuts[i - 1] + 1)
        cuts[j] = best
    return cuts[n - 1]


@exercise("palindrome_partitioner", {"palindrome_partitioner": r_palindrome})
def g_palindrome(rng):
    for s in ["", "a", "aa", "ab", "aaa", "abba", "abcba", "abacaba", "abcd", "aabb", "banana",
              "racecar", "noonabbad", "aaaaaaaaaaaaaaaaaaaab", "abcdefghijklmnop"]:
        yield "palindrome_partitioner", (s,), "cas limite"
    yield "palindrome_partitioner", (rand_str(rng, "ab", 150, 150),), "perf"
    yield "palindrome_partitioner", (rand_str(rng, "abcdefghij", 200, 200),), "perf"
    while True:
        yield "palindrome_partitioner", (rand_str(rng, rng.choice(["ab", "abc", "abcdef"]), 2, 16),)


def _packages(packages, mode):
    if not packages:
        return []
    deps = {p: {d for d in ds if d in packages} for p, ds in packages.items()}
    if any(p in ds for p, ds in deps.items()):
        return []
    indeg = {p: len(ds) for p, ds in deps.items()}
    rev = {p: [] for p in packages}
    for p, ds in deps.items():
        for d in ds:
            rev[d].append(p)
    out = []
    if mode == "layer":
        layer = sorted(p for p in packages if indeg[p] == 0)
        while layer:
            out.extend(layer)
            nxt = []
            for p in layer:
                for q in rev[p]:
                    indeg[q] -= 1
                    if indeg[q] == 0:
                        nxt.append(q)
            layer = sorted(nxt)
    else:
        q = deque(sorted(p for p in packages if indeg[p] == 0))
        while q:
            p = q.popleft()
            out.append(p)
            for x in sorted(rev[p]):
                indeg[x] -= 1
                if indeg[x] == 0:
                    q.append(x)
    return out if len(out) == len(packages) else []


PKG_NAMES = ["api", "app", "auth", "cache", "core", "db", "driver", "log", "net",
             "ui", "utils", "web", "A", "B", "C", "D", "x", "y", "z"]


@exercise("package_dependency_resolver",
          {"package_dependency_resolver": lambda p: _packages(p, "layer")},
          forbidden=["graphlib.TopologicalSorter"],
          alts=[{"package_dependency_resolver": lambda p: _packages(p, "fifo")}])
def g_packages(rng):
    fixed = [
        {"a": []}, {"a": ["a"]}, {"a": ["ghost"]}, {"a": [], "b": []}, {"b": [], "a": []},
        {"a": ["b"], "b": ["c"], "c": ["a"]}, {"a": ["b"], "b": [], "c": ["c"]},
        {"app": ["db", "log"], "db": ["log"], "log": []}, {"z": [], "y": ["z"], "x": ["y"]},
        {"a": ["b", "missing"], "b": ["missing"]},
    ]
    for p in fixed:
        yield "package_dependency_resolver", (p,), "cas limite"
    while True:
        names = rng.sample(PKG_NAMES, rng.randint(1, 8))
        order = names[:]
        rng.shuffle(order)
        pkgs = {}
        for i, name in enumerate(order):
            pkgs[name] = [d for d in order[:i] if rng.random() < 0.35]
        roll = rng.random()
        if roll < 0.2 and len(order) >= 2:
            i, j = sorted(rng.sample(range(len(order)), 2))
            pkgs[order[i]].append(order[j])
        elif roll < 0.27:
            u = rng.choice(order)
            pkgs[u].append(u)
        elif roll < 0.4:
            pkgs[rng.choice(order)].append("ghost")
        keys = list(pkgs)
        rng.shuffle(keys)
        yield "package_dependency_resolver", ({k: pkgs[k] for k in keys},)


def r_window(nums, k):
    if not nums or k <= 0 or k > len(nums):
        return []
    return [max(nums[i:i + k]) for i in range(len(nums) - k + 1)]


@exercise("sliding_window_maximum", {"sliding_window_maximum": r_window})
def g_window(rng):
    fixed = [([1], 1), ([1], 2), ([1], 0), ([1, 2], -1), ([], 0), ([-5, -2, -9], 2),
             ([3, 3, 3], 2), ([9, 8, 7, 6], 4), ([1, 3, 1, 2, 0, 5], 3), ([4, 2, 12, 3], 1)]
    for nums, k in fixed:
        yield "sliding_window_maximum", (nums, k), "cas limite"
    yield "sliding_window_maximum", ([rng.randint(-1000, 1000) for _ in range(20000)], 300), "perf"
    while True:
        nums = [rng.randint(-20, 20) for _ in range(rng.randint(0, 12))]
        yield "sliding_window_maximum", (nums, rng.randint(-1, len(nums) + 1))


# ==========================================================================
# RANG 3
# ==========================================================================

def r_brackets(s):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in s:
        if ch in "([{":
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
    return not stack


def balanced(rng, depth):
    if depth == 0 or rng.random() < 0.3:
        return rand_str(rng, "ab ", 0, 2)
    o, c = rng.choice([("(", ")"), ("[", "]"), ("{", "}")])
    return balanced(rng, depth - 1) + o + balanced(rng, depth - 1) + c + balanced(rng, depth - 1)


@exercise("bracket_validator", {"bracket_validator": r_brackets})
def g_brackets(rng):
    for s in ["(", ")", "]", "{", ")(", "((", "))", "[(])", "{[()]}", "(((((((((())))))))))",
              "abc", "([]{})", "(a[b{c}d]e)", "}{", "{[}]", "(()"]:
        yield "bracket_validator", (s,), "cas limite"
    yield "bracket_validator", ("([{" * 3000 + "}])" * 3000,), "perf"
    while True:
        s = balanced(rng, 3)
        if rng.random() < 0.5 and s:
            chars = list(s)
            i = rng.randrange(len(chars))
            chars[i] = rng.choice("()[]{}")
            s = "".join(chars)
        yield "bracket_validator", (s,)


def r_cryptic(strings):
    return sorted(strings, key=lambda s: (len(s), s.lower()))


@exercise("cryptic_sorter", {"cryptic_sorter": r_cryptic}, forbidden=["sorted()", ".sort()"],
          alts=[{"cryptic_sorter": lambda st: sorted(st, key=lambda s: (len(s), s.upper()))}])
def g_cryptic(rng):
    fixed = [["a"], ["b", "a"], ["B", "a"], ["a", "B"], ["Ab", "aB", "ab"], ["", "a", ""],
             ["abc", "ab", "a"], ["zz", "a", "Zz", "zZ"], ["Hello", "hello", "HELLO"]]
    for st in fixed:
        yield "cryptic_sorter", (st,), "cas limite"
    while True:
        st = [rand_str(rng, "abcABC", 0, 5) for _ in range(rng.randint(1, 9))]
        if rng.random() < 0.4 and st:
            st.append(rng.choice(st).swapcase())
        rng.shuffle(st)
        yield "cryptic_sorter", (st,)


def r_echo(text):
    letters = [c.lower() for c in text if c.isalpha()]
    return bool(letters) and letters == letters[::-1]


@exercise("echo_validator", {"echo_validator": r_echo})
def g_echo(rng):
    for s in ["a", "A", "ab", "aA", "Aa b", "abBA", "No lemon, no melon", "Step on no pets!",
              "Eva, can I see bees in a cave?", "hello olleh", "abca", "  a  "]:
        yield "echo_validator", (s,), "cas limite"
    while True:
        half = rand_str(rng, "abcAB", 1, 6)
        word = half + (rng.choice("xy") if rng.random() < 0.5 else "") + half[::-1]
        if rng.random() < 0.4:
            i = rng.randrange(len(word))
            word = word[:i] + rng.choice("abcz") + word[i + 1:]
        out = []
        for ch in word:
            out.append(ch.swapcase() if rng.random() < 0.3 else ch)
            if rng.random() < 0.25:
                out.append(rng.choice(" ,!"))
        yield "echo_validator", ("".join(out),)


def r_mirror(matrix):
    return [row[::-1] for row in matrix]


@exercise("mirror_matrix", {"mirror_matrix": r_mirror})
def g_mirror(rng):
    for m in [[], [[]], [[1]], [[1], [2], [3]], [[1, 1, 2]], [[0, 0], [0, 0]]]:
        yield "mirror_matrix", (m,), "cas limite"
    while True:
        w = rng.randint(1, 6)
        yield "mirror_matrix", ([[rng.randint(-9, 9) for _ in range(w)] for _ in range(rng.randint(1, 5))],)


def r_hidenp(small, big):
    i = 0
    for ch in big:
        if i < len(small) and small[i] == ch:
            i += 1
    return i == len(small)


@exercise("hidenp", {"hidenp": r_hidenp})
def g_hidenp(rng):
    for a, b in [("", ""), ("a", ""), ("a", "a"), ("A", "a"), ("abc", "abc"), ("abc", "cba"),
                 ("aab", "ab"), ("ab", "aab"), ("ab", "ba"), ("aa", "a_a")]:
        yield "hidenp", (a, b), "cas limite"
    while True:
        big = rand_str(rng, "abcd", 0, 12)
        if rng.random() < 0.5 and big:
            small = "".join(c for c in big if rng.random() < 0.5)
        else:
            small = rand_str(rng, "abcd", 0, 5)
        yield "hidenp", (small, big)


def r_inter(s1, s2):
    out = ""
    for ch in s1:
        if ch in s2 and ch not in out:
            out += ch
    return out


@exercise("inter", {"inter": r_inter})
def g_inter(rng):
    for a, b in [("", ""), ("abc", ""), ("aaa", "a"), ("aA", "A"), ("a b", " "), ("zyx", "xyz"),
                 ("padinton", "paqefwtdjetyiytjneytjoeyjnejeyj")]:
        yield "inter", (a, b), "cas limite"
    while True:
        yield "inter", (rand_str(rng, "abcdefA ", 0, 10), rand_str(rng, "abcdefA ", 0, 10))


DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def to_base(value, base):
    if value == 0:
        return "0"
    out = ""
    while value:
        out = DIGITS[value % base] + out
        value //= base
    return out


def r_base(number, from_base, to_base_):
    if not (2 <= from_base <= 36 and 2 <= to_base_ <= 36) or not number:
        return "ERROR"
    value = 0
    for ch in number:
        d = DIGITS.find(ch)
        if d < 0 or d >= from_base:
            return "ERROR"
        value = value * from_base + d
    return to_base(value, to_base_)


@exercise("number_base_converter", {"number_base_converter": r_base})
def g_base(rng):
    fixed = [("0", 10, 2), ("0", 2, 36), ("1", 2, 2), ("10", 10, 10), ("007", 10, 2), ("Z", 36, 2),
             ("ZZ", 36, 10), ("1010", 2, 16), ("2", 2, 10), ("9", 8, 10), ("A", 10, 16),
             ("123", 10, 37), ("123", 0, 10), ("123", 10, 1), ("123", -2, 10), ("12 3", 10, 2),
             ("1.5", 10, 2), ("-12", 10, 2), ("777", 8, 2), ("FFFFFFFF", 16, 2)]
    for n, f, t in fixed:
        yield "number_base_converter", (n, f, t), "cas limite"
    while True:
        f, t = rng.randint(2, 36), rng.randint(2, 36)
        n = to_base(rng.randint(0, 10 ** rng.randint(1, 12)), f)
        if rng.random() < 0.15:
            n = n + DIGITS[min(35, f + rng.randint(0, 3))] if f < 36 else n + "!"
        yield "number_base_converter", (n, f, t)


def r_pattern(text):
    return sum(1 for a, b in zip(text, text[1:])
               if a.isdigit() and b.isdigit() and int(b) == int(a) + 1)


@exercise("pattern_tracker", {"pattern_tracker": r_pattern})
def g_pattern(rng):
    for s in ["", "1", "12", "21", "90", "89", "0123456789", "1212", "11", "a1b", "12 23"]:
        yield "pattern_tracker", (s,), "cas limite"
    while True:
        yield "pattern_tracker", (rand_str(rng, "0123456789ab", 0, 15),)


def r_anagram(s1, s2):
    def norm(s):
        return Counter(c.lower() for c in s if c != " ")
    return norm(s1) == norm(s2)


@exercise("anagram", {"anagram": r_anagram})
def g_anagram(rng):
    for a, b in [("a", "A"), ("a", "b"), ("", " "), ("ab", "a b"), ("aab", "abb"), ("a", "aa"),
                 ("School master", "The classroom"), ("Astronomer", "Moon starer"), ("abc", "")]:
        yield "anagram", (a, b), "cas limite"
    while True:
        a = rand_str(rng, "abcdAB ", 1, 10)
        b = list(a)
        rng.shuffle(b)
        b = "".join(c.swapcase() if rng.random() < 0.3 else c for c in b)
        if rng.random() < 0.4:
            b = b + rng.choice("ab") if rng.random() < 0.5 else b[1:]
        yield "anagram", (a, b)


def r_shadow(list1, list2):
    return sorted(list1 + list2)


@exercise("shadow_merge", {"shadow_merge": r_shadow})
def g_shadow(rng):
    for a, b in [([], []), ([1], []), ([], [1]), ([5], [1]), ([1, 1], [1, 1]), ([-3, 0], [-5, 2]),
                 ([4, 5, 6], [1, 2, 3])]:
        yield "shadow_merge", (a, b), "cas limite"
    yield "shadow_merge", (sorted_list(rng, 20000, -10 ** 6, 10 ** 6),
                           sorted_list(rng, 20000, -10 ** 6, 10 ** 6)), "perf"
    while True:
        yield "shadow_merge", (sorted_list(rng, rng.randint(0, 8), -10, 10),
                               sorted_list(rng, rng.randint(0, 8), -10, 10))


def r_permutation(s1, s2):
    return Counter(s1) == Counter(s2)


@exercise("string_permutation_checker", {"string_permutation_checker": r_permutation})
def g_permutation(rng):
    for a, b in [("a", "a"), ("a", "A"), ("ab", "ba "), (" ", " "), ("aab", "abb"), ("!?", "?!"),
                 ("a", "aa"), ("dormitory", "dirty room")]:
        yield "string_permutation_checker", (a, b), "cas limite"
    while True:
        a = rand_str(rng, "abcA !", 0, 10)
        b = list(a)
        rng.shuffle(b)
        b = "".join(b)
        roll = rng.random()
        if roll < 0.2:
            b = b.swapcase()
        elif roll < 0.4:
            b = b + rng.choice("ab ")
        elif roll < 0.5 and b:
            b = b[:-1] + rng.choice("xyz")
        yield "string_permutation_checker", (a, b)


def r_sculptor(text):
    out, k = [], 0
    for ch in text:
        if ch.isalpha():
            out.append(ch.lower() if k % 2 == 0 else ch.upper())
            k += 1
        else:
            out.append(ch)
    return "".join(out)


@exercise("string_sculptor", {"string_sculptor": r_sculptor})
def g_sculptor(rng):
    for s in ["a", "A", "ab", "AB", "1", "   ", "a1b", "a b c d", "!!!aaa", "HELLO"]:
        yield "string_sculptor", (s,), "cas limite"
    while True:
        yield "string_sculptor", (rand_str(rng, "abcXYZ 12!.", 0, 14),)


def r_twist(arr, k):
    if not arr:
        return []
    n = len(arr)
    k %= n
    return arr[n - k:] + arr[:n - k]


@exercise("twist_sequence", {"twist_sequence": r_twist})
def g_twist(rng):
    for a, k in [([1], 0), ([1], 1), ([1], 100), ([1, 2], 2), ([1, 2], 3), ([], 0),
                 ([1, 2, 3, 4], 4), ([1, 2, 3, 4], 8), ([1, 1, 2], 1)]:
        yield "twist_sequence", (a, k), "cas limite"
    while True:
        a = [rng.randint(0, 9) for _ in range(rng.randint(1, 8))]
        yield "twist_sequence", (a, rng.randint(0, 3 * len(a)))


def r_whisper(text, shift):
    out = []
    for ch in text:
        if "a" <= ch <= "z":
            out.append(chr((ord(ch) - 97 + shift) % 26 + 97))
        elif "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 + shift) % 26 + 65))
        else:
            out.append(ch)
    return "".join(out)


@exercise("whisper_cipher", {"whisper_cipher": r_whisper})
def g_whisper(rng):
    for t, s in [("a", 0), ("z", 1), ("Z", 1), ("a", -1), ("A", -1), ("abc", 26), ("abc", 52),
                 ("abc", -27), ("xyz", 100), ("Hello, World!", -5), ("123 !?", 7)]:
        yield "whisper_cipher", (t, s), "cas limite"
    while True:
        yield "whisper_cipher", (rand_str(rng, "abcxyzABCXYZ 1!", 0, 15), rng.randint(-60, 60))


# ==========================================================================
# RANG 6
# ==========================================================================

def run_ops(cls, ctor, ops, void=()):
    """Crée l'objet puis enchaîne les appels ; renvoie la liste des résultats.

    Les méthodes de `void` (-> None) ne comptent pas dans le résultat.
    ("find_eq", (x, y)) compare deux représentants : obj.find(x) == obj.find(y).
    """
    obj = cls(*ctor)
    out = []
    for meth, args in ops:
        if meth == "find_eq":
            out.append(obj.find(args[0]) == obj.find(args[1]))
        elif meth in void:
            getattr(obj, meth)(*args)
            out.append(None)
        else:
            out.append(getattr(obj, meth)(*args))
    return out


def class_exercise(name, cls_name, ref_cls, var, void=(), **kw):
    """Exo « classe » : un test = constructeur + suite d'appels de méthodes."""
    def ref(ctor, ops):
        return run_ops(ref_cls, ctor, ops, void)

    def student(module):
        cls = getattr(module, cls_name)
        return lambda ctor, ops: run_ops(cls, ctor, ops, void)

    def show(args):
        ctor, ops = args
        parts = [f"{var} = {cls_name}({', '.join(map(repr, ctor))})"]
        for meth, a in ops:
            if meth == "find_eq":
                parts.append(f"{var}.find({a[0]!r}) == {var}.find({a[1]!r})")
            else:
                parts.append(f"{var}.{meth}({', '.join(map(repr, a))})")
        return "; ".join(parts)

    def parse(text):
        stmts = [s.strip() for s in text.split(";") if s.strip()]
        first = ast.parse(stmts[0]).body[0].value
        ctor = tuple(ast.literal_eval(a) for a in first.args)
        ops = []
        for s in stmts[1:]:
            e = ast.parse(s, mode="eval").body
            if isinstance(e, ast.Compare):
                ops.append(("find_eq", (ast.literal_eval(e.left.args[0]),
                                        ast.literal_eval(e.comparators[0].args[0]))))
            else:
                ops.append((e.func.attr, tuple(ast.literal_eval(a) for a in e.args)))
        return cls_name, (ctor, ops)

    return exercise(name, {cls_name: ref}, required=[cls_name], student={cls_name: student},
                    parse=parse, show={cls_name: show}, **kw)


# --- prefix_dictionary ----------------------------------------------------

class RefPrefixDictionary:
    def __init__(self):
        self.words, self.prefixes = set(), set()

    def insert(self, word):
        self.words.add(word)
        self.prefixes.update(word[:i] for i in range(len(word) + 1))

    def search(self, word):
        return word in self.words

    def starts_with(self, prefix):
        return prefix in self.prefixes


@class_exercise("prefix_dictionary", "PrefixDictionary", RefPrefixDictionary, "d", void=("insert",))
def g_prefix_dictionary(rng):
    yield "PrefixDictionary", ((), [("search", ("a",)), ("starts_with", ("a",))]), "cas limite"
    yield "PrefixDictionary", ((), [("insert", ("a",)), ("search", ("a",)), ("search", ("aa",)),
                                    ("starts_with", ("a",))]), "cas limite"
    yield "PrefixDictionary", ((), [("insert", ("abc",)), ("insert", ("abc",)), ("search", ("abc",)),
                                    ("search", ("ab",)), ("starts_with", ("abcd",))]), "cas limite"
    words = [rand_str(rng, "abcdefghij", 5, 12) for _ in range(3000)]
    ops = [("insert", (w,)) for w in words]
    ops += [(rng.choice(("search", "starts_with")), (rand_str(rng, "abcdefghij", 1, 8),)) for _ in range(3000)]
    yield "PrefixDictionary", ((), ops), "perf"
    while True:
        alpha = rng.choice(("ab", "abc", "abcde", "xyz"))
        ops = []
        for _ in range(rng.randint(1, 25)):
            meth = rng.choice(("insert", "insert", "search", "starts_with"))
            ops.append((meth, (rand_str(rng, alpha, 1, 6),)))
        yield "PrefixDictionary", ((), ops)


# --- pack_strings ---------------------------------------------------------

def _pack_parse(text):
    e = ast.parse(text, mode="eval").body
    return "roundtrip", (ast.literal_eval(e.args[0].args[0]),)


def _pack_student(module):
    def roundtrip(strs):
        packed = module.pack(list(strs))
        if not isinstance(packed, str):
            return f"pack() a renvoyé un {type(packed).__name__}, pas un str"
        return module.unpack(packed)
    return roundtrip


@exercise("pack_strings", {"roundtrip": lambda strs: list(strs)}, forbidden=["json", "pickle", "eval"],
          required=["pack", "unpack"], student={"roundtrip": _pack_student}, parse=_pack_parse,
          show={"roundtrip": lambda a: f"unpack(pack({a[0]!r}))"})
def g_pack_strings(rng):
    for strs in ([], [""], ["", ""], [" "], ["#"], [":"], ["\n"], ["3#abc"], ["1:", "2:"], ["\\", "\\\\"],
                 ['"', "'"], ["a" * 1000], ["0"], ["00", "0"], ["é", "中文", "🙂"], ["", "a", ""],
                 ["4#", "#4", "#", "##"], ["None"], ["[]", "[\"\"]"]):
        yield "roundtrip", (strs,), "cas limite"
    yield "roundtrip", ([rand_str(rng, "ab#:\n ,|0123", 0, 30) for _ in range(5000)],), "perf"
    alphabets = ("abc", "#:0123456789", " \n\t,;|", "\\\"'", "aé中🙂#", "abc#:1 \n")
    while True:
        alpha = rng.choice(alphabets)
        yield "roundtrip", ([rand_str(rng, alpha, 0, 8) for _ in range(rng.randint(0, 8))],)


# --- task_order -----------------------------------------------------------

def r_task_order(n, prereqs):
    succ = [[] for _ in range(n)]
    indeg = [0] * n
    for a, b in prereqs:
        succ[b].append(a)
        indeg[a] += 1
    ready = [i for i in range(n) if indeg[i] == 0]
    heapq.heapify(ready)
    out = []
    while ready:
        u = heapq.heappop(ready)
        out.append(u)
        for v in succ[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                heapq.heappush(ready, v)
    return out if len(out) == n else []


def _dag(rng, n, m, cycle=False):
    order = list(range(n))
    rng.shuffle(order)
    pairs = set()
    for _ in range(m):
        i, j = sorted(rng.sample(range(n), 2)) if n > 1 else (0, 0)
        if i != j:
            pairs.add((order[j], order[i]))
    if cycle and n > 1:
        i, j = sorted(rng.sample(range(n), 2))
        pairs.add((order[i], order[j]))
    pairs = [list(p) for p in pairs]
    rng.shuffle(pairs)
    return pairs


@exercise("task_order", {"task_order": r_task_order}, forbidden=["graphlib.TopologicalSorter"])
def g_task_order(rng):
    for n, pre in ((0, []), (1, []), (1, [[0, 0]]), (2, [[0, 1]]), (3, [[0, 1], [1, 2], [2, 0]]),
                   (5, []), (3, [[2, 0], [2, 1]]), (4, [[0, 3], [1, 3], [2, 3]]), (6, [[5, 4], [3, 2]]),
                   (4, [[1, 0], [2, 1], [3, 2], [1, 3]])):
        yield "task_order", (n, pre), "cas limite"
    yield "task_order", (5000, _dag(rng, 5000, 20000)), "perf"
    yield "task_order", (5000, [[i + 1, i] for i in range(4999)]), "perf"
    while True:
        n = rng.randint(2, 12)
        yield "task_order", (n, _dag(rng, n, rng.randint(0, 2 * n), cycle=rng.random() < 0.3))


# --- redundant_link -------------------------------------------------------

def r_redundant_link(edges):
    parent = list(range(len(edges) + 1))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for u, v in edges:
        ru, rv = find(u), find(v)
        if ru == rv:
            return [u, v]
        parent[ru] = rv
    return []


def _redundant_graph(rng, n):
    edges = [[rng.randint(1, i - 1), i] for i in range(2, n + 1)]
    labels = list(range(1, n + 1))
    rng.shuffle(labels)
    edges = [[labels[u - 1], labels[v - 1]] for u, v in edges]
    present = {frozenset(e) for e in edges}
    while True:
        u, v = rng.sample(range(1, n + 1), 2)
        if frozenset((u, v)) not in present:
            break
    edges.append([u, v])
    rng.shuffle(edges)
    return [e if rng.random() < 0.5 else e[::-1] for e in edges]


@exercise("redundant_link", {"redundant_link": r_redundant_link})
def g_redundant_link(rng):
    for edges in ([[1, 2], [2, 3], [3, 1]], [[2, 1], [3, 2], [1, 3]], [[1, 2], [2, 3], [3, 4], [4, 1]],
                  [[3, 4], [1, 2], [2, 4], [3, 5], [2, 5]], [[1, 3], [3, 4], [1, 5], [3, 5], [2, 3]]):
        yield "redundant_link", (edges,), "cas limite"
    yield "redundant_link", (_redundant_graph(rng, 5000),), "perf"
    while True:
        yield "redundant_link", (_redundant_graph(rng, rng.randint(3, 12)),)


# --- union_find_system ----------------------------------------------------

class RefUnionFind:
    def __init__(self, n):
        self.parent = list(range(n))

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, x, y):
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return False
        self.parent[rx] = ry
        return True

    def connected(self, x, y):
        return self.find(x) == self.find(y)


@class_exercise("union_find_system", "UnionFind", RefUnionFind, "uf")
def g_union_find_system(rng):
    yield "UnionFind", ((1,), [("connected", (0, 0)), ("union", (0, 0)), ("find_eq", (0, 0))]), "cas limite"
    yield "UnionFind", ((3,), [("union", (0, 1)), ("union", (1, 0)), ("union", (2, 2)), ("connected", (0, 2)),
                               ("union", (2, 0)), ("connected", (1, 2))]), "cas limite"
    n = 20000
    ops = [("union", (rng.randrange(n), rng.randrange(n))) for _ in range(20000)]
    ops += [("connected", (rng.randrange(n), rng.randrange(n))) for _ in range(20000)]
    yield "UnionFind", ((n,), ops), "perf"
    yield "UnionFind", ((n,), [("union", (i, i + 1)) for i in range(n - 1)] + [("connected", (0, n - 1))]), "perf"
    while True:
        n = rng.randint(1, 10)
        ops = []
        for _ in range(rng.randint(1, 20)):
            meth = rng.choice(("union", "union", "connected", "find_eq"))
            ops.append((meth, (rng.randrange(n), rng.randrange(n))))
        yield "UnionFind", ((n,), ops)


# --- cache_keeper ---------------------------------------------------------

class RefCacheKeeper:
    def __init__(self, capacity):
        self.capacity, self.data = capacity, {}

    def get(self, key):
        if key not in self.data:
            return -1
        self.data[key] = self.data.pop(key)
        return self.data[key]

    def put(self, key, value):
        self.data.pop(key, None)
        self.data[key] = value
        if len(self.data) > self.capacity:
            del self.data[next(iter(self.data))]


@class_exercise("cache_keeper", "CacheKeeper", RefCacheKeeper, "c", void=("put",),
                forbidden=["collections.OrderedDict"])
def g_cache_keeper(rng):
    yield "CacheKeeper", ((1,), [("get", (1,)), ("put", (1, 1)), ("get", (1,)), ("put", (2, 2)), ("get", (1,)),
                                 ("get", (2,))]), "cas limite"
    yield "CacheKeeper", ((2,), [("put", (1, 1)), ("put", (1, 10)), ("put", (2, 2)), ("put", (3, 3)),
                                 ("get", (1,)), ("get", (2,))]), "cas limite"
    yield "CacheKeeper", ((2,), [("put", (1, 1)), ("put", (2, 2)), ("put", (1, 5)), ("put", (3, 3)),
                                 ("get", (2,)), ("get", (1,)), ("get", (3,))]), "cas limite"
    yield "CacheKeeper", ((2,), [("put", (0, 0)), ("get", (0,)), ("put", (-1, -1)), ("get", (-1,))]), "cas limite"
    ops = []
    for _ in range(100000):
        k = rng.randrange(3000)
        ops.append(("get", (k,)) if rng.random() < 0.5 else ("put", (k, rng.randrange(10 ** 6))))
    yield "CacheKeeper", ((1000,), ops), "perf"
    while True:
        cap = rng.randint(1, 4)
        ops = []
        for _ in range(rng.randint(1, 20)):
            k = rng.randrange(6)
            ops.append(("get", (k,)) if rng.random() < 0.4 else ("put", (k, rng.randrange(100))))
        yield "CacheKeeper", ((cap,), ops)


# --- min_heap -------------------------------------------------------------

class RefMinHeap:
    def __init__(self):
        self.data = []

    def push(self, val):
        heapq.heappush(self.data, val)

    def pop(self):
        return heapq.heappop(self.data) if self.data else None

    def peek(self):
        return self.data[0] if self.data else None

    def size(self):
        return len(self.data)


@class_exercise("min_heap", "MinHeap", RefMinHeap, "h", void=("push",), forbidden=["heapq"])
def g_min_heap(rng):
    yield "MinHeap", ((), [("peek", ()), ("pop", ()), ("size", ())]), "cas limite"
    yield "MinHeap", ((), [("push", (0,)), ("peek", ()), ("pop", ()), ("pop", ()), ("size", ())]), "cas limite"
    yield "MinHeap", ((), [("push", (2,)), ("push", (2,)), ("push", (-3,)), ("push", (2,)), ("pop", ()),
                           ("pop", ()), ("size", ()), ("pop", ()), ("pop", ()), ("pop", ())]), "cas limite"
    ops = [("push", (rng.randint(-10 ** 6, 10 ** 6),)) for _ in range(50000)]
    ops += [("pop", ()) for _ in range(50000)]
    yield "MinHeap", ((), ops), "perf"
    while True:
        ops = []
        for _ in range(rng.randint(1, 25)):
            meth = rng.choice(("push", "push", "push", "pop", "peek", "size"))
            ops.append((meth, (rng.randint(-20, 20),) if meth == "push" else ()))
        yield "MinHeap", ((), ops)


# --- trie_autocomplete ----------------------------------------------------

def r_trie_autocomplete(words, prefix):
    return sorted({w for w in words if w.startswith(prefix)})


@exercise("trie_autocomplete", {"trie_autocomplete": r_trie_autocomplete})
def g_trie_autocomplete(rng):
    for words, prefix in ((["a"], "a"), (["a"], "ab"), (["abc", "abc", "ab"], "ab"), (["Apple", "apple"], "a"),
                          (["Apple", "apple"], "A"), (["b", "a", "c"], ""), (["car", "car", "car"], ""),
                          (["ab", "a"], "abc"), (["zeta", "Zeta", "zebra", "ZEBRA"], "ze")):
        yield "trie_autocomplete", (words, prefix), "cas limite"
    words = [rand_str(rng, "abcdefgh", 3, 12) for _ in range(20000)]
    yield "trie_autocomplete", (words, "ab"), "perf"
    while True:
        alpha = rng.choice(("ab", "abc", "aAbB", "xyz"))
        words = [rand_str(rng, alpha, 1, 6) for _ in range(rng.randint(0, 12))]
        yield "trie_autocomplete", (words, rand_str(rng, alpha, 0, 3))


# --- bridge_finder --------------------------------------------------------

def r_bridge_finder(graph):
    tin, low, timer, bridges = {}, {}, 0, []
    for root in graph:
        if root in tin:
            continue
        tin[root] = low[root] = timer
        timer += 1
        stack = [(root, None, iter(graph[root]))]
        while stack:
            u, parent, it = stack[-1]
            for v in it:
                if v == parent:
                    continue
                if v in tin:
                    low[u] = min(low[u], tin[v])
                else:
                    tin[v] = low[v] = timer
                    timer += 1
                    stack.append((v, u, iter(graph.get(v, []))))
                    break
            else:
                stack.pop()
                if parent is not None:
                    low[parent] = min(low[parent], low[u])
                    if low[u] > tin[parent]:
                        bridges.append((min(u, parent), max(u, parent)))
    return sorted(bridges)


def _graph(rng, n, extra):
    adj = {i: set() for i in range(n)}
    for i in range(1, n):
        if rng.random() < 0.9:
            j = rng.randrange(i)
            adj[i].add(j)
            adj[j].add(i)
    for _ in range(extra):
        if n > 1:
            u, v = rng.sample(range(n), 2)
            adj[u].add(v)
            adj[v].add(u)
    labels = rng.sample(range(n * 3), n)
    return {labels[u]: sorted(labels[v] for v in vs) for u, vs in adj.items()}


@exercise("bridge_finder", {"bridge_finder": r_bridge_finder})
def g_bridge_finder(rng):
    for g in ({0: []}, {0: [], 1: []}, {5: [7], 7: [5]}, {0: [1], 1: [0], 2: [3], 3: [2]},
              {0: [1, 2, 3], 1: [0], 2: [0], 3: [0]}, {0: [1], 1: [0, 2], 2: [1, 3, 4], 3: [2, 4], 4: [2, 3]},
              {0: [1, 3], 1: [0, 2], 2: [1, 3], 3: [0, 2], 4: []}, {3: [1], 1: [3, 2], 2: [1]}):
        yield "bridge_finder", (g,), "cas limite"
    yield "bridge_finder", (_graph(rng, 600, 200),), "perf"
    yield "bridge_finder", ({i: [j for j in (i - 1, i + 1) if 0 <= j < 500] for i in range(500)},), "perf"
    while True:
        n = rng.randint(1, 10)
        yield "bridge_finder", (_graph(rng, n, rng.randint(0, n)),)
