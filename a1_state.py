#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hinger Project
Coursework 001 for: CMP-6058A Artificial Intelligence

Task1: Basic Game Class.

@author: A6 (NAIHAO GE 100517154, JIAYU JIANG 100529404, and ZHICHENG LU 100529435)
This Task was completed by ZhiCheng Lu
@date:   19/10/2025
"""


class State:

    def __init__(self, grid):
        """
        读取初始棋盘并做二维深拷贝；记录行列数与步数计数，避免外部修改影响内部状态。
        Read the initial board and perform a two-dimensional deep copy; record the number of rows and columns along with the move count to prevent external modifications from affecting the internal state.
        """
        if grid is None:
            raise ValueError("Grid must be provided for initialization.")
        self.grid = [row[:] for row in grid]  # deep copy
        self.m = len(grid)
        self.n = len(grid[0])
        self.step_num = 0

        # 仅用于打印：标记“上一手刚被移动”的格子，控制台高亮显示
        self.cell_index_moved = None

    def __str__(self):
        """
        将棋盘渲染为多行字符串；若某格是最近一次落子，则用红色标记，便于观察。
         Render the chessboard as a multi-line string; if a square represents the most recent move, mark it in red for easier observation.
        """
        out = ""
        for row_index, row in enumerate(self.grid):
            for col_index, value in enumerate(row):
                if self.cell_index_moved == (row_index, col_index):
                    out += f"\033[31m{value}\033[0m "
                else:
                    out += f"{value} "
            out += "\n"
        return out

    def get_valuable_neighbour_list(self, row_index, col_index):
        """
        返回 (row_index, col_index) 的 8 邻域内，值 > 0 的邻居；格式为 [r, c, val]。
         Returns the neighbours with values > 0 within the 8-neighbourhood of (row_index, col_index); formatted as [r, c, val].
        """
        remain_cell_list = []
        directions_list = [
             (0, -1),  (0, 1),
            (1, -1),  (1, 0),  (1, 1)
        ]
        for direct_row_offset, direct_col_offset in directions_list:
            current_row_index = row_index + direct_row_offset
            current_col_index = col_index + direct_col_offset

            # 边界判断：行在 [0, m)，列在 [0, n)  Boundary: rows in [0, m), columns in [0, n)
            if 0 <= current_row_index < self.m and 0 <= current_col_index < self.n:
                current_cell_value = self.grid[current_row_index][current_col_index]
                # 仅保留值 > 0 的邻格  Only retain neighbours with values > 0
                if current_cell_value > 0:
                    remain_cell_list.append([
                        current_row_index,
                        current_col_index,
                        current_cell_value
                    ])

        return remain_cell_list

    def moves_non_gen(self, row_index, col_index):
        """
        原地执行一步：(r,c) 自减 1，然后分别统计步前/步后区域数；
        若 after > before，则命中 hinger（直接胜）。
        Execute one step in place: Decrement (r, c) by 1, then count the number of regions before and after the step respectively;
        if after > before, then hit the hinge (direct win).
        """
        print(f"select cell index: ({row_index}, {col_index})")

        regions_before_move = self.numRegions()

        # 越界直接拒绝 Direct refusal for overstepping boundaries
        if 0 <= row_index < self.m and 0 <= col_index < self.n:
            self.cell_index_moved = (row_index, col_index)

            cell_value = self.grid[row_index][col_index]

            # 仅允许 value >= 1 的格子减 1  Only cells where value >= 1 may be decremented by 1.
            if cell_value >= 1:
                self.step_num += 1
                print("*" * 30 + f" ROUND {self.step_num} START " + "*" * 30)

                self.grid[row_index][col_index] = cell_value - 1

                regions_after_move = self.numRegions()

                # 打印当前棋盘 Print the current chessboard
                print(self)

                # 命中 hinger 的判定：区域数变多 Determination of hitting the hinge: the number of areas increases
                if regions_after_move > regions_before_move:
                    print(f"Somebody wins! Move ({row_index}, {col_index}) was a hinger.")
                    exit()

                else:
                    print(f"Move ({row_index}, {col_index}) done. No win now.")
                    print("*" * 30 + f" ROUND {self.step_num} END   " + "*" * 30)

            else:
                print("Can't move cell than less than 1")
        else:
            print("Can't move cell out of bounds")

    def moves(self):
        """
        生成器：对每个值 > 0 的格子尝试自减 1，逐个产出新 State（不修改当前对象）。
         Generator: Attempt to decrement each cell value greater than zero by one, sequentially producing new States (without modifying the current object).
        """
        for row_index in range(self.m):
            for col_index in range(self.n):
                if self.grid[row_index][col_index] > 0:
                    # 深拷贝避免污染原棋盘
                    new_grid = [row[:] for row in self.grid]
                    new_grid[row_index][col_index] -= 1

                    new_state = State(new_grid)
                    # 记录刚移动的位置，供打印高亮使用
                    new_state.cell_index_moved = (row_index, col_index)

                    yield new_state

    def collect_region(self, row_index, col_index, visited):
        """
        从给定起点出发，按 8 邻接收集值 > 0 的连通块；使用栈实现的 DFS，避免递归。
          Starting from a given origin, collect connected components with values > 0 using the 8-neighbour adjacency list; implement DFS using a stack to avoid recursion.
        """
        stack = [(row_index, col_index)]
        region = set()

        while stack:
            current_row, current_col = stack.pop()

            # 已访问直接跳过，防止重复
            if (current_row, current_col) in visited:
                continue

            visited.add((current_row, current_col))
            region.add((current_row, current_col))

            # 获取cell临近的cell list
            neighbour_list = self.get_valuable_neighbour_list(current_row, current_col)
            for neighbour_row, neighbour_col, neighbour_val in neighbour_list:
                if (neighbour_row, neighbour_col) not in visited:
                    stack.append((neighbour_row, neighbour_col))

        # 返回该连通块及更新后的 visited
        return region, visited

    def numRegions(self):
        """
        统计当前棋盘的“活动区域”数量（值 > 0 的 8 邻接连通块数）。
         Count the number of 'active regions' on the current board (i.e., the number of 8-adjacent connected components with values greater than zero).
        """
        regions_list = []
        visited = set()

        for row_index in range(self.m):
            for col_index in range(self.n):
                if self.grid[row_index][col_index] > 0 and (row_index, col_index) not in visited:
                    region, visited = self.collect_region(row_index, col_index, visited)
                    regions_list.append(region)

        return len(regions_list)

    def numHingers(self):
        """
        统计当前状态的 hinger 数：遍历一步可达的新状态，若区域数相较当前增加，则计为 1。
        Count the number of hingers in the current state: traverse all reachable new states in a single step. If the number of regions increases relative to the current state, count it as 1.
        """
        regions_before_move = self.numRegions()
        hinger_count = 0

        # 遍历所有一步可达的状态 用这个moves来做
        for next_state in self.moves():
            regions_after_move = next_state.numRegions()

            # 如果活跃区域比之前多了 说明移除的cell是hinger
            if regions_after_move > regions_before_move:
                hinger_count += 1

        return hinger_count

    def show_hingers_test(self):
        """
        打印棋盘并用红色标出所有 hinger 位置，最后输出总数。
        说明：hinger 只可能出现在值 == 1 的格子（1→0 时可能改变连通性）。
        Print the chessboard and mark all hinge positions in red, then output the total count.
        """
        region_before = self.numRegions()
        hinger_cells = set()

        for row_index in range(self.m):
            for col_index in range(self.n):
                if self.grid[row_index][col_index] == 1:
                    new_grid = [row[:] for row in self.grid]
                    new_grid[row_index][col_index] = 0
                    new_state = State(new_grid)

                    if new_state.numRegions() > region_before:
                        hinger_cells.add((row_index, col_index))

        print("\nCurrent state (hinger will be red):")
        for row_index, row in enumerate(self.grid):
            for col_index, val in enumerate(row):
                if (row_index, col_index) in hinger_cells:
                    print(f"\033[31m{val}\033[0m", end=" ")
                else:
                    print(val, end=" ")
            print()

        print(f"\nTotal hingers number is : {len(hinger_cells)}\n")

    def win(self):
        """Base on the current state, if any next step can win then Return True"""
        for next_state in self.moves():
            if next_state.numHingers() > 0:
                return True
        return False

    def lose(self):
        """if all the next step can make another people to win then Return True"""
        # 如果当前已经是必胜局 就不算输
        if self.win():
            return False

        # 如果所有下一步状态都让对方能赢 则这是必败局
        for next_state in self.moves():
            if not next_state.win():  # 找到一个能避免输的就不是必败
                return False
        return True

    def clone(self):
        """返回当前状态的深拷贝 Return a deep copy of the current State.
        """
        new_grid = [row[:] for row in self.grid]
        new_state = State(new_grid)
        # getattr if cell_index_moved are not defined it will return the next element
        new_state.cell_index_moved = getattr(self, "cell_index_moved", None)
        new_state.step_num = self.step_num
        return new_state


    def tester(self):
        """
        简单自测：输出“一步后继”的数量与当前 hinger 数，并高亮展示 hinger 位置。
        Simple self-test: Output the number of "step-by-step" sequences and the current hinge count, highlighting the hinge positions.
        """

        # numRegions test
        print(f"current regions num: {self.numRegions()}")

        # neighbour cell list test
        return_li = self.get_valuable_neighbour_list(row_index=0, col_index=1)
        print("(0, 1) cell active neighbour: " + str(return_li))

        return_li = self.get_valuable_neighbour_list(row_index=0, col_index=4)
        print("(0, 4) cell active neighbour: " + str(return_li))

        print(f"Win test: {self.win()}")
        print(f"Lose test: {self.lose()}")

        # move non-generator test

        # out of bounds check
        self.moves_non_gen(0, 6)
        # cell's value check
        self.moves_non_gen(0, 3)

        self.moves_non_gen(0, 4)
        self.moves_non_gen(0, 1)
        self.moves_non_gen(0, 0)
        self.moves_non_gen(1, 1)

        # test moves func (for all the state after one move)
        print(f"All possible result num for one move: {len(list(self.moves()))}")

        # numHingers test
        print(f"Current hinger num: {self.numHingers()}")

        # mark all the hingers
        self.show_hingers_test()
        print(f"All possible result num for one move: {len(list(self.moves()))}")
        print(f"Current hinger num: {self.numHingers()}")
        self.show_hingers_test()



if __name__ == '__main__':
    # 初始棋盘（可自行修改） Initial board layout
    start_grid = [
        [1, 1, 0, 0, 2],
        [1, 1, 0, 0, 0],
        [0, 0, 1, 1, 1],
        [0, 0, 0, 1, 1]
    ]

    starter = State(start_grid)
    print("init state: \n" + str(starter))

    # 运行内置测试   Run built-in tests
    starter.tester()
