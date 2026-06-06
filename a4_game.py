#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hinger Project
Coursework 001 for: CMP-6058A Artificial Intelligence

Task 4: The core code for the Game without GUI.

@author: A6 (NAIHAO GE 100517154, JIAYU JIANG 100529404, and ZHICHENG LU 100529435)
This Task was completed by JIAYU JIANG and zhicheng lu.
@date:   28/10/2025

"""

import random
from a1_state import State
from a3_agent import Agent
from a2_path import cal_time

@cal_time
def random_grid(m, n, p=0.6, value_max=3, max_retry=5):
    """
    随机生成棋盘（无 hinger 起始盘）；
    - 每个格子以概率 p 取 [1, value_max]；
    - 激活格数量至少占总格数的 1/3；
    - 若含 hinger 则重新生成；
    - 若尝试过多仍未找到，则返回全 1 棋盘。
    Generate a random grid (hinger-free start);
    - each cell has prob p to be [1, value_max];
    - at least 1/3 of cells are active;
    - retry if hinger exists;
    - fallback: full-ones board.
    """
    total_cells = m * n
    attempt = 0

    while attempt < max_retry:
        attempt += 1

        # 初始化全 0 棋盘
        grid = [[0 for _ in range(n)] for _ in range(m)]
        active_count = 0

        # 随机生成非零格
        for row_index in range(m):
            for col_index in range(n):
                if random.random() < p:
                    grid[row_index][col_index] = random.randint(1, value_max)
                    active_count += 1

        # 若激活格少于总格三分之一，则随机补足
        min_active = total_cells // 3
        if active_count < min_active:
            # 随机补足至 1/3
            need_add = min_active - active_count
            all_coords = [(i, j) for i in range(m) for j in range(n)]
            random.shuffle(all_coords)
            for i, j in all_coords[:need_add]:
                grid[i][j] = random.randint(1, value_max)

        # 若全为 0，直接填满全 1
        if all(v == 0 for row in grid for v in row):
            grid = [[1 for _ in range(n)] for _ in range(m)]

        # 检查是否存在 hinger
        state = State(grid)
        if state.numHingers() == 0:
            print(f"try time count: {attempt}/{max_retry}")
            return grid

    # 若超出尝试次数仍不满足，则退而求其次：全 1 棋盘
    print(f"[Warn] Could not find hinger-free grid after {max_retry} attempts, using full-1 grid.")
    return [[1 for _ in range(n)] for _ in range(m)]


class HingerGame:
    """Core logic class for the Hinger Game (without GUI)."""

    def __init__(self, grid):
        """初始化棋盘状态与控制变量 Initialize game state."""
        self.state = State(grid)
        self.cur = 0  # 0 表示 Player A; 1 表示 Player B
        self.hinger_hit_ever = False
        self.game_over = False

        self.agentA = None
        self.agentB = None
        self.nameA = "Player A"
        self.nameB = "Player B"

    # Player & Agent Configuration
    def set_agents(self, mode="Human vs AI"):
        """
        根据模式配置玩家类型；
        mode 可取 "Human vs Human", "Human vs AI", "AI vs AI"
        Configure players based on play mode.
        """
        if mode == "Human vs Human":
            self.agentA = None
            self.agentB = None
        elif mode == "Human vs AI":
            self.agentA = None
            self.agentB = Agent(name="CPU-B") if Agent else None
        elif mode == "AI vs AI":
            self.agentA = Agent(name="CPU-A") if Agent else None
            self.agentB = Agent(name="CPU-B") if Agent else None
        else:
            raise ValueError("Invalid play mode")

    # Utility/Rule Checks
    def is_legal(self, row_index, col_index):
        """
        判断格子是否可落子：未越界且值 > 0；
        Check if a cell is valid (in bounds & >0).
        """
        return (
            0 <= row_index < self.state.m
            and 0 <= col_index < self.state.n
            and self.state.grid[row_index][col_index] > 0
        )

    def board_all_zero(self):
        """
        判断当前棋盘是否全为 0；
        Return True if all cells are zero.
        """
        # 直接复用 State.grid 结构，不再独立定义
        return all(v == 0 for row in self.state.grid for v in row)

    # Game Mechanics
    def apply_move(self, row_index, col_index):
        """
        在副本上执行一步操作并更新当前状态；
        若区域数增加（命中 hinger），返回 True。
        Apply one move and update state;
        return True if region count increases (hinger hit).
        """
        if not self.is_legal(row_index, col_index):
            raise ValueError(f"Illegal move at ({row_index},{col_index})")

        # 复用 State 的 clone() 来创建棋盘副本
        new_state = self.state.clone()
        new_state.grid[row_index][col_index] -= 1
        new_state.cell_index_moved = (row_index, col_index)

        before = self.state.numRegions()
        after = new_state.numRegions()

        self.state = new_state

        if after > before:
            self.hinger_hit_ever = True
            self.game_over = True
            return True
        return False

    def is_draw(self):
        """
        判断是否平局：全为 0 且过程中未命中过 hinger；
        Return True if board cleared and no hinger ever hit.
        """
        return self.board_all_zero() and not self.hinger_hit_ever

    # Turn Management
    def current_agent(self):
        """返回当前玩家的 Agent 对象。Return current player's agent."""
        return self.agentA if self.cur == 0 else self.agentB

    def current_name(self):
        """返回当前玩家名称。Return current player's name."""
        return self.nameA if self.cur == 0 else self.nameB

    def opponent_name(self):
        """返回对手名称。Return opponent's name."""
        return self.nameB if self.cur == 0 else self.nameA

    def switch_turn(self):
        """切换回合。Switch player turn."""
        self.cur ^= 1

    # AI Interface
    def ai_decide_move(self, mode="alphabeta"):
        """
        请求当前 AI 决策落子；
        尝试调用 move(state, mode)，若签名不兼容则退化为 move(state)。
        Ask current AI to decide move using given mode.
        """
        agent = self.current_agent()
        if agent is None:
            return None

        # 调用 a3.Agent 的接口
        try:
            return agent.move(self.state, mode=mode)
        except TypeError:
            return agent.move(self.state)
        except Exception as e:
            raise RuntimeError(f"AI Error: {e}")


if __name__ == '__main__':
    # 生成随机棋盘 random grid test
    print("Testing random_grid() ...")
    grid = random_grid(8, 8)
    state = State(grid)
    print(state)
    print(f"Hingers in start: {state.numHingers()}")
    print("random_grid() test end. It can work.")
