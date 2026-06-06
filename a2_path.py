#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hinger Project
Coursework 001 for: CMP-6058A Artificial Intelligence

Task 2: Use BFS, DFS, IDDFS, Astar to find path.

@author: A6 (NAIHAO GE 100517154, JIAYU JIANG 100529404, and ZHICHENG LU 100529435)
This Task was completed by Naihao Ge.
@date:   20/10/2025
"""

from a1_state import State
from collections import deque
from bisect import insort
import matplotlib.pyplot as plt
import time


# Timer Decorator
def cal_time(func):
    """ times a function and prints the result.
    Adds time to return dict for easy performance comparison.
    """

    def wrapper(*args, **kwargs):
        t0 = time.perf_counter()
        res = func(*args, **kwargs)
        dt = time.perf_counter() - t0
        print(f"[Time] {func.__name__}: {dt:.5f}s")
        if isinstance(res, dict):
            res = {**res, "time": dt}
        return res

    return wrapper


def freeze_grid(grid):
    """Convert 2D list to a hashable tuple-of-tuples.
    Needed so board states can be stored in sets/dicts (lists are unhashable).
    """
    return tuple(tuple(row) for row in grid)


def grids_equal(g1, g2):
    """Check if the board is binary only 0 and 1
    Used to enforce valid input for BFS/DFS/IDDFS/A*
    """
    if len(g1) != len(g2):
        return False
    for i in range(len(g1)):
        if g1[i] != g2[i]:
            return False
    return True


def is_grid_binary(state_obj: State) -> bool:
    """Return True iff every cell is 0 or 1.
    Used to enforce the spec in the classic path functions (BFS/DFS/IDDFS/A* unit).
    """
    for row in state_obj.grid:
        for v in row:
            if v not in (0, 1):
                return False
    return True


def is_safe_state(state_obj: State, state_type: str):
    """SAFE = no hinger present *right now*.
    If you see the print during debugging, it means the candidate state is illegal for a SAFE path.
    """
    if state_obj.numHingers() != 0:
        print(f"The {state_type} state is not safe! Path END.")
        return False
    return True


def active_cells(state_obj: State):
    """Set of coordinates (i, j) for all NON‑ZERO cells.
    We consistently treat any non‑zero as 'active' so non‑binary boards still work for min_safe().
    """
    return {(i, j) for i in range(state_obj.m) for j in range(state_obj.n) if state_obj.grid[i][j] != 0}


def init_check(start_state: State, end_state: State, *, require_binary: bool = True):
    """Quick gatekeeper for common pre‑conditions.
    Both start/end must be SAFE no hinger on the board now and
    goal's active set ⊆ Start's active set (you can only turn things off → not conjure new actives).
    """
    if require_binary and not (is_grid_binary(start_state) and is_grid_binary(end_state)):
        print("Start/End must be binary (0/1).")
        return False
    if not is_safe_state(start_state, "start") or not is_safe_state(end_state, "end"):
        return False
    if not active_cells(end_state).issubset(active_cells(start_state)):
        print("End state's active cells must be a subset of Start state's (by non-zero definition).")
        return False
    return True


def show_path(path_states):
    # print each state along a path in order.
    for step_id, st in enumerate(path_states):
        print(f"Step {step_id}:\n{st}")
    print(f"Total steps: {len(path_states) - 1}")


def states_to_moves(path_states):
    """Convert list of State objects to list of moves [(i, j), ...].
    Uses saved move index if available, else finds the changed cell by diff.
    """
    if not path_states or len(path_states) <= 1:
        return []
    moves = []
    prev = path_states[0]
    for nxt in path_states[1:]:
        ij = getattr(nxt, "cell_index_moved", None)
        if ij is None:
            # Fallback diff: find the first changed cell
            pi = pj = None
            for i in range(prev.m):
                for j in range(prev.n):
                    if prev.grid[i][j] != nxt.grid[i][j]:
                        pi, pj = i, j
                        break
                if pi is not None:
                    break
            ij = (pi, pj)
        moves.append(ij)
        prev = nxt
    return moves


# find coordinates
def chebyshev_neighbors(i, j, m, n):
    """Yield all 8 neighbors (king moves). Bound-checked.
    """
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            if di == 0 and dj == 0:
                continue
            ni, nj = i + di, j + dj
            if 0 <= ni < m and 0 <= nj < n:
                yield ni, nj


def step_cost(prev_state: State, next_state: State) -> int:
    """ Compute true step cost of one legal move
    """

    ij = getattr(next_state, "cell_index_moved", None)
    if ij is None:
        # No stamp? detect the changed cell by diff
        pi = pj = None
        for i in range(prev_state.m):
            for j in range(prev_state.n):
                if prev_state.grid[i][j] != next_state.grid[i][j]:
                    pi, pj = i, j
                    break
            if pi is not None:
                break
        ij = (pi, pj)
    i, j = ij
    cnt = 0
    for ni, nj in chebyshev_neighbors(i, j, prev_state.m, prev_state.n):
        if prev_state.grid[ni][nj] != 0:  # non-zero == active
            cnt += 1
    return 1 + cnt


def path_total_cost(path_states):
    """Sum true step costs along the path.
       Returns 0 if path empty or single state.
       Used for fair cost comparison between algorithms.
    """
    if not path_states or len(path_states) == 1:
        return 0
    total = 0
    for u, v in zip(path_states[:-1], path_states[1:]):
        total += step_cost(u, v)
    return total


#  BFS Arithmetic
@cal_time
def _path_BFS_rich(start_state: State, end_state: State, verbose=True):
    """Breadth-First Search on implicit state graph.
    Finds the fewest-step safe path on binary boards.
    visited counts how many nodes were expanded.
    """
    if init_check(start_state, end_state, require_binary=True) == False:
        return {"found": False, "steps": None, "visited": 0, "path": None}
    # Early exit — identical boards
    if grids_equal(start_state.grid, end_state.grid):
        return {"found": True, "steps": 0, "visited": 1, "path": [start_state]}

    q = deque([(start_state, [start_state])])  # FIFO queue of (state, path)
    seen = {freeze_grid(start_state.grid)}  # seen = already enqueued
    expanded = 0  # count pops

    if verbose:
        print("*" * 20 + " BFS SEARCH START " + "*" * 20)
        print(f"Start State:\n{start_state}")
        print(f"End State:\n{end_state}\n")

    while q:
        current_state, current_path = q.popleft()
        expanded += 1

        if grids_equal(current_state.grid, end_state.grid):
            if verbose:
                print("*" * 20 + " BFS FOUND SAFE PATH " + "*" * 20)
                show_path(current_path)
                print("=" * 20)
            return {
                "path": current_path,
                "found": True,
                "steps": len(current_path) - 1,
                "visited": expanded,
            }

        for next_state in current_state.moves():
            # Skip any state that contains a hinger now (not SAFE)
            if next_state.numHingers() != 0:
                continue
            k = freeze_grid(next_state.grid)
            if k in seen:
                continue
            seen.add(k)
            q.append((next_state, current_path + [next_state]))
            if verbose:
                print(
                    f"Expand move at {getattr(next_state, 'cell_index_moved', None)}, "
                    f"queue={len(q)}, seen={len(seen)}"
                )

    if verbose:
        print("\nNo safe path found (BFS). Expanded:", expanded)
    return {"path": None, "found": False, "steps": None, "visited": expanded}


# DFS Arithmetic
@cal_time
def _path_DFS_rich(start_state: State, end_state: State, verbose=True):
    """Depth‑First Search.
    - Uses a Python list as a stack .
    - Not optimal in steps; good for exploring deep quickly.
    """
    if init_check(start_state, end_state, require_binary=True) == False:
        return {"found": False, "steps": None, "visited": 0, "path": None}
    if grids_equal(start_state.grid, end_state.grid):
        return {"found": True, "steps": 0, "visited": 1, "path": [start_state]}

    if verbose:
        print("*" * 20 + " DFS SEARCH START " + "*" * 20)
        print(f"Start State:\n{start_state}")
        print(f"End State:\n{end_state}\n")

    stack = [(start_state, [start_state])]
    seen = {freeze_grid(start_state.grid)}
    expanded = 0

    while stack:
        current_state, current_path = stack.pop()
        expanded += 1

        if grids_equal(current_state.grid, end_state.grid):
            if verbose:
                print("*" * 20 + " DFS FOUND SAFE PATH " + "*" * 20)
                show_path(current_path)
                print("=" * 20)
            return {
                "path": current_path,
                "found": True,
                "steps": len(current_path) - 1,
                "visited": expanded,
            }

        for next_state in current_state.moves():
            if next_state.numHingers() != 0:
                continue
            k = freeze_grid(next_state.grid)
            if k in seen:
                continue
            seen.add(k)
            stack.append((next_state, current_path + [next_state]))
            if verbose:
                print(
                    f"Expand move index {getattr(next_state, 'cell_index_moved', None)}, "
                    f"stack={len(stack)}, seen={len(seen)}"
                )

    if verbose:
        print("\nNo safe path found (DFS). Expanded:", expanded)
    return {"path": None, "found": False, "steps": None, "visited": expanded}


# IDDFS Arithmetic
@cal_time
def _path_IDDFS_rich(start_state: State, end_state: State, verbose=True):
    """Iterative Deepening DFS.
      Depth limit starts at 0 and grows by 1.
    """
    if init_check(start_state, end_state, require_binary=True) == False:
        return {"found": False, "steps": None, "visited": 0, "path": None}
    if grids_equal(start_state.grid, end_state.grid):
        return {"found": True, "steps": 0, "visited": 1, "path": [start_state]}

    # Tighter depth limit: number of active (non-zero) cells that must be removed
    need_remove = len(active_cells(start_state) - active_cells(end_state))
    max_depth = need_remove
    expanded = 0

    if verbose:
        print("*" * 20 + " IDDFS SEARCH START " + "*" * 20)
        print(f"need_remove = {need_remove}, set max_depth = {max_depth}\n")

    def dfs_limited(current_state, path, depth, limit, seen):
        nonlocal expanded
        expanded += 1
        if grids_equal(current_state.grid, end_state.grid):
            return path
        if depth >= limit:
            return None
        for next_state in current_state.moves():
            if next_state.numHingers() != 0:
                continue
            k = freeze_grid(next_state.grid)
            if k in seen:
                continue
            seen.add(k)
            res = dfs_limited(next_state, path + [next_state], depth + 1, limit, seen)
            if res is not None:
                return res
        return None

    for limit in range(0, max_depth + 1):
        if verbose:
            print(f"[IDDFS] depth limit = {limit}")
        seen = {freeze_grid(start_state.grid)}
        ans = dfs_limited(start_state, [start_state], 0, limit, seen)
        if ans is not None:
            if verbose:
                print("*" * 20 + " IDDFS FOUND SAFE PATH " + "*" * 20)
                show_path(ans)
                print("=" * 20)
            return {"found": True, "steps": len(ans) - 1, "visited": expanded, "path": ans}

    if verbose:
        print("\nNo safe path found (IDDFS). Expanded:", expanded)
    return {"found": False, "steps": None, "visited": expanded, "path": None}


# A* Arithmetic

def _astar_unit_or_true(start_state: State, end_state: State, hfunc, use_true_cost: bool, verbose=True, *,
                        require_binary=True):
    """A* search core unit or true cost. We keep an ordered open list
    sorted by f = g + h using bisect.insort, pop the best state, and
    skip ones already closed. For each move we relax g (unit=+1 or true
    step cost), recompute f, and reinsert. Stops when end matches, returns
    the path; otherwise reports no safe path.
    """

    if init_check(start_state, end_state, require_binary=require_binary) == False:
        return {"found": False, "steps": None, "visited": 0, "path": None}
    if grids_equal(start_state.grid, end_state.grid):
        return {"found": True, "steps": 0, "visited": 1, "path": [start_state]}

    if verbose:
        print("*" * 20 + (" A* TRUE-COST " if use_true_cost else " A* UNIT ") + "SEARCH START " + "*" * 20)
        print(f"Start State:\n{start_state}")
        print(f"End State:\n{end_state}\n")

    start_k = freeze_grid(start_state.grid)
    g_cost = {start_k: 0}  # best g we know for each board
    tie = 0
    open_list = []  # (f, tie, g, state, path)
    insort(open_list, (hfunc(start_state), tie, 0, start_state, [start_state]))
    closed = set()  # boards we fully expanded
    expanded = 0

    while open_list:
        f, _, g, current_state, path = open_list.pop(0)  # pop the best
        cur_k = freeze_grid(current_state.grid)
        if cur_k in closed:
            continue
        closed.add(cur_k)
        expanded += 1

        if grids_equal(current_state.grid, end_state.grid):
            if verbose:
                print("*" * 20 + " A* FOUND SAFE PATH " + "*" * 20)
                show_path(path)
                print("=" * 20)
            return {"found": True, "steps": len(path) - 1, "visited": expanded, "path": path}

        for next_state in current_state.moves():
            if next_state.numHingers() != 0:
                continue
            k = freeze_grid(next_state.grid)
            step = step_cost(current_state, next_state) if use_true_cost else 1
            new_g = g + step
            # if we found a cheaper g for this board → push/update
            if new_g < g_cost.get(k, 10 ** 18):
                g_cost[k] = new_g
                tie += 1
                new_f = new_g + hfunc(next_state)
                insort(open_list, (new_f, tie, new_g, next_state, path + [next_state]))
                if verbose:
                    print(
                        f"Expand move at {getattr(next_state, 'cell_index_moved', None)}, "
                        f"g={new_g}, h={hfunc(next_state)}, f={new_f}, open={len(open_list)}"
                    )

    if verbose:
        print("\nNo safe path found (A*). Expanded:", expanded)
    return {"path": None, "found": False, "steps": None, "visited": expanded}


@cal_time
def _path_ASTAR_rich(start_state: State, end_state: State, verbose=True):
    """
    This is the unit-cost version of A-star. Each step adds one to the path cost g.
    The heuristic counts how many active cells in the current state are not in the goal
    Since each move can only turn off one active cell, this gives a lower-bound estimate it’s admissible and consistent.
    It then calls the shared A-star core to find the fewest-step safe path.
    """
    goal_active = active_cells(end_state)
    h = lambda s: len(active_cells(s) - goal_active)
    return _astar_unit_or_true(start_state, end_state, hfunc=h, use_true_cost=False, verbose=verbose,
                               require_binary=True)


#  path_A wrapper
@cal_time
def path_A(start_state: State, end_state: State, hfunc=None, verbose=True):
    """Non‑spec helper Run A* with UNIT costs and an optional custom heuristic.
    Default h is the same as above extra actives vs goal.
    """
    if hfunc is None:
        goal_active = active_cells(end_state)
        hfunc = lambda s: len(active_cells(s) - goal_active)
    return _astar_unit_or_true(start_state, end_state, hfunc=hfunc, use_true_cost=False, verbose=verbose,
                               require_binary=True)


# Minimum total cost safe path
@cal_time
def _path_minSafe_rich(start_state: State, end_state: State, verbose=True):
    """
        This is the true-cost A-star.
        It uses the real step cost from the assignment and works on non-binary grids.
        All non-zero cells count as active.
        It finds the safe path with the minimum total cost.
    """
    goal_active = active_cells(end_state)
    h = lambda s: len(active_cells(s) - goal_active)
    return _astar_unit_or_true(start_state, end_state, hfunc=h, use_true_cost=True, verbose=verbose,
                               require_binary=False)


# Spec compliant  wrappers

def path_BFS(start_state: State, end_state: State):
    """Return [(i, j), ...] or None."""
    res = _path_BFS_rich(start_state, end_state, verbose=False)
    path_states = res.get("path")
    return None if path_states is None else states_to_moves(path_states)


def path_DFS(start_state: State, end_state: State):
    """Return [(i, j), ...] or None."""
    res = _path_DFS_rich(start_state, end_state, verbose=False)
    path_states = res.get("path")
    return None if path_states is None else states_to_moves(path_states)


def path_IDDFS(start_state: State, end_state: State):
    """Return [(i, j), ...] or None."""
    res = _path_IDDFS_rich(start_state, end_state, verbose=False)
    path_states = res.get("path")
    return None if path_states is None else states_to_moves(path_states)


def path_astar(start_state: State, end_state: State):
    """Lowercase spec name. Return [(i, j), ...] or None."""
    res = _path_ASTAR_rich(start_state, end_state, verbose=False)
    path_states = res.get("path")
    return None if path_states is None else states_to_moves(path_states)


def min_safe(start_state: State, end_state: State):
    """
    Inputs MAY be non‑binary we only care about non‑zero vs zero for "active.
    Returns a minimum‑total‑cost SAFE path under the TRUE step cost, or None.
    """
    res = _path_minSafe_rich(start_state, end_state, verbose=False)
    path_states = res.get("path")
    return None if path_states is None else states_to_moves(path_states)


# Comparison

def compare(start_state: State, end_state: State):
    # Print a small table comparing algorithms.

    print("\n" + "=" * 60)
    print("COMPARE SEARCH ALGORITHMS")
    print("=" * 60)

    algos = [
        ("BFS", _path_BFS_rich),
        ("DFS", _path_DFS_rich),
        ("IDDFS", _path_IDDFS_rich),
        ("A*(unit)", _path_ASTAR_rich),  # unit-cost A*
        ("A*(true|min)", _path_minSafe_rich),  # true-cost A* (min total cost)
    ]

    results = []
    for name, func in algos:
        print(f"\n>>> Running {name} ...")
        res = func(start_state, end_state, verbose=False)
        path_states = res.get("path")
        total_cost = path_total_cost(path_states) if path_states else None  # always use TRUE cost for the table
        results.append((name, res.get("found", False), res.get("time", 0.0),
                        res.get("steps", None), res.get("visited", 0), total_cost))

    print("\n" + "-" * 100)
    print(f"{'Algorithm':<14} {'Found':<7} {'Time(s)':<10} {'Steps':<7} {'Expanded':<9} {'TotalCost':<10}")
    print("-" * 100)
    for name, found, t, steps, expanded, cost in results:
        steps_str = str(steps) if steps is not None else "—"
        cost_str = str(cost) if cost is not None else "—"
        print(f"{name:<14} {str(found):<7} {t:<10.6f} {steps_str:<7} {expanded:<9} {cost_str:<10}")
    print("-" * 100 + "\n")
    return results


# Back‑compat alias
def compare_algorithms(start_state: State, end_state: State):
    return compare(start_state, end_state)


def plot_results(results):
    # Matplotlib bar chart

    names = [r[0] for r in results]
    time_sec = [r[2] for r in results]
    expanded = [r[4] for r in results]

    # Time comparison
    plt.figure()
    plt.bar(names, time_sec)
    plt.title("Search Time (s)")
    plt.ylabel("Seconds")
    plt.xlabel("Algorithm")
    plt.tight_layout()

    # Expanded comparison
    plt.figure()
    plt.bar(names, expanded)
    plt.title("Nodes Expanded")
    plt.ylabel("Count")
    plt.xlabel("Algorithm")
    plt.tight_layout()

    plt.show()


#  tester

def tester():
    # Quick smoke test that matches the assignment vibe
    print("*" * 20 + " a2_path tester " + "*" * 20)
    start_grid = [
        [1, 1, 1, 1],
        [1, 1, 1, 1],
        [1, 1, 1, 1],
        [1, 1, 1, 1]
    ]
    end_grid = [
        [1, 1, 1, 1],
        [0, 1, 1, 1],
        [0, 0, 1, 1],
        [0, 0, 0, 1]
    ]
    s = State(start_grid)
    e = State(end_grid)

    # Spec wrappers return list of moves or None
    moves_bfs = path_BFS(s, e)
    moves_dfs = path_DFS(s, e)
    moves_iddfs = path_IDDFS(s, e)
    moves_astar = path_astar(s, e)
    moves_min = min_safe(s, e)

    print("BFS moves:", moves_bfs)
    print("DFS moves:", moves_dfs)
    print("IDDFS moves:", moves_iddfs)
    print("A* (unit) moves:", moves_astar)
    print("A* (true|min) moves:", moves_min)

    # Comparison and plotting uses rich engines
    res = compare(s, e)
    try:
        plot_results(res)
    except Exception as _:
        # Some environments
        print("[Warn] Matplotlib backend is not available; skip plotting.")


if __name__ == "__main__":
    tester()
