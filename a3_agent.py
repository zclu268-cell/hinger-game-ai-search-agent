#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hinger Project
Coursework 001 for: CMP-6058A Artificial Intelligence

Task3: Make an agent with minimax, alphabeta, MCTS to cal best move.

@author: A6 (NAIHAO GE 100517154, JIAYU JIANG 100529404, and ZHICHENG LU 100529435)
This Task was completed by JIAYU JIANG.
@date:   27/10/2025
"""

from a1_state import State
import time
import random
from a2_path import plot_results, cal_time
import matplotlib.pyplot as plt
import math

class Agent:
    def __init__(self, size=(3, 3), init_state=None, name='A9'):
        self.name = name
        if init_state is not None:
            self.state = State(init_state)
            self.size = (len(init_state), len(init_state[0]))
        else:
            print("No input initial state provided.")
            grid = [[1 for m in range(size[1])] for n in range(size[0])]
            self.state = State(grid)
            self.size = size

        # to record model Indication
        self.metrics = {
            "minimax_calls": 0,
            "alphabeta_calls": 0,
            "mcts_playouts": 0
        }


    def __str__(self):
        agent_str = f"Init state:\n{self.state}Agent: {self.name} Size: ({self.size[0]}x{self.size[1]})"

        return agent_str

    @cal_time
    def move(self, state, mode='minimax', debug_flag=False):
        """根据不同算法选择下一步落子坐标 返回推荐的(row, col) 坐标"""
        # 初始化变量
        best_move = None
        # 需要给一个默认参数
        best_value = -float('inf')

        # 遍历所有可能的移动
        for next_state in state.moves():
            # 计算该移动对应的分数之后会接入minimax或alphabeta获取每一步的分值用于最优解的获取
            # following course example Lecture3 (Depth-limited Minimax)
            # the search depth will be set to 3 or 4 maybe (to balance lookahead accuracy and computational cost)
            # but we also use evaluation to help control
            # 课程中说depth设为2~4是比较好的深度 最好能包括到对手的下一步再进行move 3或4作为depth既能考虑当前又可以有一定前瞻性
            if mode == 'minimax':
                value = self.minimax(next_state, depth=4, maximizing=False, debug_flag=debug_flag)

            elif mode == 'alphabeta':
                value = self.alphabeta(next_state, depth=4, alpha=-float('inf'), beta=float('inf'), maximizing=False, debug_flag=debug_flag)

            elif mode == 'mcts':
                value = self.montecarlo(state, simulation_times=30, try_depth=5, debug_flag=True)

            else:
                raise "Unsupported mode: choose 'minimax' or 'alphabeta' or 'mcts'"


            # 记录当前最优移动
            if value > best_value:
                best_value = value
                best_move = next_state.cell_index_moved

        print(f"[{mode.upper()}] Agent {self.name} chooses move {best_move} "
              f"with score {best_value:.0f}")

        return best_move


    def evaluate(self, state, player):
        """根据当前棋盘state与player返回局面分值 +1 表示对 MAX 有利 -1 表示对 MIN 有利 0 表示未分胜负 """
        # todo all the weight of the option can be tuning maybe 针对对于胜利更有帮助的option其权重适当增加
        # and the weight of these options is base on the importance of the part
        # 基础项：区域数量-越碎越不好 base option: structure of state space   more is worse
        region_penalty = -0.3 * state.numRegions()

        # 可行动数（mobility）-能走越多越好   more is better
        mobility = len(list(state.moves()))
        mobility_bonus = 0.1 * mobility

        # 潜在赢面：下一步能形成hinger的走法数 potentially winning moves
        potential_hingers = sum(1 for state_obj in state.moves() if state_obj.numHingers() > 0)
        potential_bonus = 0.5 * potential_hingers

        # 风险项：当前局面本身是否危险 risk option: current hingers num to define if it's dangerous now
        danger_penalty = -1 if state.numHingers() > 0 else 0

        # evaluation function = f(结构 + 可行动力 + 胜率估计 + 风险控制)    structure + mobility + Win rate estimate + risk mangement
        raw_score = region_penalty + mobility_bonus + potential_bonus + danger_penalty

        # todo 碰到一次score很高的情况 会强制主导搜索进入这个分支 所以将其进行归一化
        # alpha/minimax 对极值好像不敏感 使用这个tanh对score进行归一化
        # once the score is really high(almost 4) it will force the MCTS to explore this path more frequently
        # and alpha&minimax seems insensitive to extreme values it's only happen on MCTS. so use this tanh to normalize the score
        score = math.tanh(raw_score)

        # 棋盘已经空了 则为平局 if all the cell is 0, then no one win
        if all(val == 0 for row in state.grid for val in row):
            return 0

        # 对于不一样的玩家对象 反转其score 因为两者的目的不一致 if the player is not MAX then reverse the score because they have different target
        if player == 'MAX':
            return score
        else:
            return -score


    def minimax(self, state, depth, maximizing, debug_flag=False):
        """Minimax 搜索 等于是全展开但是有depth限制"""
        self.metrics["minimax_calls"] = self.metrics.get("minimax_calls", 0) + 1

        if debug_flag == True:
            # print(f"Depth {depth}, maximizing={maximizing}, numHingers={state.numHingers()}")
            print(f"{'  ' * (3 - depth)}Depth {depth} | {'MAX' if maximizing else 'MIN'} | regions={state.numRegions()} | hingers={state.numHingers()}")

        # 深度为0 或 出现hingers 或 平局 则终止
        if depth == 0 or state.numHingers() > 0 or all(val == 0 for row in state.grid for val in row):
            # 注意：这里传入 MAX 或 MIN 决定 evaluate 的正负方向
            if maximizing == True:
                player = 'MAX'
            else:
                player = 'MIN'
            return self.evaluate(state, player)

        # MAX-尽量取高分
        if maximizing == True:
            max_eval = -float('inf')
            for next_state in state.moves():
                eval_val = self.minimax(next_state, depth - 1, False, debug_flag)
                # eval_val = self.minimax(next_state, depth - 1, False)
                max_eval = max(max_eval, eval_val)
            return max_eval

        # MIN-尽量取低分
        else:
            min_eval = float('inf')
            for next_state in state.moves():
                eval_val = self.minimax(next_state, depth - 1, True, debug_flag)
                # eval_val = self.minimax(next_state, depth - 1, True)
                min_eval = min(min_eval, eval_val)
            return min_eval


    def alphabeta(self, state, depth, alpha, beta, maximizing, debug_flag=False):
        """Alpha-Beta 剪枝优化的 Minimax 搜索 """
        self.metrics["alphabeta_calls"] = self.metrics.get("alphabeta_calls", 0) + 1

        if debug_flag == True:
            # print(f"Depth {depth}, maximizing={maximizing}, numHingers={state.numHingers()}")
            print(f"{'  ' * (3 - depth)}Depth {depth} | alpha {alpha} | beta {beta} | {'MAX' if maximizing else 'MIN'} | regions={state.numRegions()} | hingers={state.numHingers()}")

        # 深度为0 或 出现hingers 或 平局 则终止
        if depth == 0 or state.numHingers() > 0 or all(val == 0 for row in state.grid for val in row):
            player = 'MAX' if maximizing else 'MIN'
            return self.evaluate(state, player)

        # MAX-尽量提高alpha
        if maximizing:
            value = -float('inf')
            for next_state in state.moves():
                value = max(value, self.alphabeta(next_state, depth - 1, alpha, beta, False))
                alpha = max(alpha, value)
                if alpha >= beta:
                    # β 剪枝：MIN 不可能选更大的值
                    break
            return value

        # MIN-尽量降低beta
        else:
            value = float('inf')
            for next_state in state.moves():
                value = min(value, self.alphabeta(next_state, depth - 1, alpha, beta, True))
                beta = min(beta, value)
                if beta <= alpha:
                    # α 剪枝：MAX 不可能选更小的值
                    break
            return value


    def montecarlo(self, state, simulation_times=20, try_depth=5, debug_flag=False):
        """蒙特卡洛决策算法-其实本质还是经验主义 尽可能模拟每一步之后 算出每步预期的期望值 再进行行动
        对每个可能的cell做若干次随机模拟 然后统计分数取平均分作为该落子的预期价值 最后选择一颗预期最高的cell 进行move"""
        best_move = None
        best_score = -float('inf')

        # 遍历所有可能的下一步
        for next_state in state.moves():
            self.metrics["mcts_playouts"] = self.metrics.get("mcts_playouts", 0) + simulation_times
            total_score = 0

            # 对这个落子进行多次随机模拟
            for index in range(simulation_times):
                # 拷贝当前棋盘
                current_state = State(next_state.grid)
                # 随机玩几步得到结果分 这里用了最简单的Monte Carlo Simulation(radom)
                # todo 可能可以考虑使用任务中的win函数来对mcts进行反馈？ 也可以考虑使用课件中的UCT selection policy进行改进
                # 也可以加上负反馈：如果下一步会形成hinger 相应的减分
                score = self.random_playout(current_state, try_depth)

                total_score += score

            avg_score = total_score / simulation_times

            if debug_flag:
                print(f"Move {next_state.cell_index_moved} This Move Avg Score is {avg_score:.3f}")

            if avg_score > best_score:
                best_score = avg_score
                best_move = next_state.cell_index_moved

        print(f"*MCTS* Agent {self.name} chooses move {best_move} with avg score {best_score:.3f}")
        return best_score


    def random_playout(self, state, try_depth):
        """从当前的棋盘开始随机玩若干步（或直到结束） 最后用 evaluate 打分"""
        depth_cnt = 0
        current_player = 'MAX'

        while depth_cnt < try_depth:
            # 如果局面已分出胜负或平局，则停止
            if state.numHingers() > 0 or all(val == 0 for row in state.grid for val in row):
                break

            # 所有可落子
            moves = list(state.moves())
            if not moves:
                break

            # 随机选一步进行move
            state = random.choice(moves)
            # 轮换玩家
            if current_player == 'MAX':
                current_player = 'MIN'
            depth_cnt += 1

        # 返回最终局面的打分
        return self.evaluate(state, current_player)

    def compare_algorithms(self, state):
        """比较 Minimax 与 Alpha-Beta 的运行时间、得分和剪枝情况"""
        print("\n" + "=" * 60)
        print(f"Comparing algorithms for Agent {self.name}")
        print("=" * 60)

        results = []

        for mode in ['minimax', 'alphabeta', "mcts"]:
            start_time = time.perf_counter()
            best_move = self.move(state, mode=mode)
            end_time = time.perf_counter()
            elapsed = end_time - start_time

            # 获取该步最终分值
            if mode == 'minimax':
                value = self.minimax(state, depth=3, maximizing=True, debug_flag=False)
            elif mode == 'alphabeta':
                value = self.alphabeta(state, depth=3,alpha=-float('inf'), beta=float('inf'), maximizing=True, debug_flag=False)
            elif mode == 'mcts':
                value = self.montecarlo(state, simulation_times=30, try_depth=5, debug_flag=False)

            results.append((mode.upper(), best_move, elapsed, value))


        # 打印表格
        print(f"\n{'Algorithm':<12}{'Best Move':<15}{'Time (s)':<12}{'Eval Score':<12}")
        print("-" * 60)
        for mode, move, elapsed, value in results:
            print(f"{mode:<12}{str(move):<15}{elapsed:<12.5f}{value:<12.2f}")
        print("-" * 60)

        try:
            # 输出额外性能指标
            print("\nExtra Metrics (Performance Indicators)")
            print("-" * 60)
            print(f"Minimax nodes expanded : {self.metrics.get('minimax_calls', 0)}")
            print(f"Alpha-Beta nodes expanded : {self.metrics.get('alphabeta_calls', 0)}")
            print(f"MCTS playouts simulated : {self.metrics.get('mcts_playouts', 0)}")
            print("-" * 60)

            # 将这些指标附加到结果中，便于可视化
            results.append(("Extra", None, None,
                            f"Mini:{self.metrics['minimax_calls']} | "
                            f"Alpha:{self.metrics['alphabeta_calls']} | "
                            f"MCTS:{self.metrics['mcts_playouts']}", None))

            plot_results(results, metrics=self.metrics)
        except Exception as _:
            # Some environments
            print("[Warn] Matplotlib backend is not available; skip plotting.")


def plot_results(results, metrics=None):
    names = [r[0] for r in results if r[0] != "Extra"]
    time_sec = [r[2] for r in results if r[0] != "Extra"]

    # --------- 图1：时间对比 ---------
    plt.figure()
    plt.bar(names, time_sec, color=['#5DADE2', '#58D68D', '#F5B041'])
    plt.title("Search Time Comparison")
    plt.ylabel("Seconds")
    plt.xlabel("Algorithm")
    for i, v in enumerate(time_sec):
        plt.text(i, v, f"{v:.3f}", ha='center', va='bottom', fontsize=8)
    plt.tight_layout()

    # 图2：节点展开数vs模拟次数  expanded nodes & platout simulated times
    if metrics:
        plt.figure()
        algo_names = ['Minimax', 'Alpha-Beta', 'MCTS']
        expanded_counts = [
            metrics.get("minimax_calls", 0),
            metrics.get("alphabeta_calls", 0),
            metrics.get("mcts_playouts", 0)
        ]
        plt.bar(algo_names, expanded_counts, color=['#76D7C4', '#F1948A', '#AF7AC5'])
        plt.title("Nodes Expanded / Playouts Simulated")
        plt.ylabel("Count")
        plt.xlabel("Algorithm")
        for i, v in enumerate(expanded_counts):
            plt.text(i, v, str(v), ha='center', va='bottom', fontsize=8)
        plt.tight_layout()

    plt.show()




def tester():
    print("=" * 40)
    print(f"running tester()")
    print("=" * 40)

    # test_grid = [
    #     [1, 1, 1, 0],
    #     [1, 0, 1, 1],
    #     [1, 1, 0, 1],
    #     [0, 1, 1, 1]
    # ]

    # test_grid = [
    #     [0, 0, 0, 0],
    #     [0, 0, 0, 0],
    #     [0, 0, 0, 0],
    #     [0, 0, 0, 0]
    # ]

    # agent = Agent(init_state=test_grid)
    # print(agent)
    # print("\nRunning Minimax...\n")
    # best_move = agent.move(agent.state, mode='minimax', debug_flag=False)
    # print(f"Minimax will chose move: {best_move}")
    #
    # print("\nRunning alphabeta...\n")
    # best_move = agent.move(agent.state, mode='alphabeta', debug_flag=False)
    # print(f"alphabeta will chose move: {best_move}")
    #
    # print("\nRunning Monte Carlo...\n")
    # best_move = agent.move(agent.state, mode='mcts', debug_flag=True)
    # print(f"MCTS will chose move: {best_move}")

    test_grid = [
        [1, 1, 0, 1, 1],
        [1, 1, 1, 1, 0],
        [1, 1, 0, 1, 1],
        [0, 1, 1, 1, 0]
    ]

    test_grid = [
        [1, 1, 0, 1],
        [1, 1, 1, 1],
        [1, 1, 0, 1],
        [0, 1, 1, 1]
    ]
    agent = Agent(init_state=test_grid)
    print(agent)
    agent.compare_algorithms(agent.state)


if __name__ == '__main__':
    # start_grid = [
    #     [1, 1, 1, 1],
    #     [1, 1, 1, 1],
    #     [1, 1, 1, 1],
    #     [1, 1, 1, 1]
    # ]
    #
    # hinger_agent = Agent(size=(3, 3), init_state=start_grid)
    # print(hinger_agent)
    #
    #
    #
    # # start_state = State(start_grid)
    # best_move = hinger_agent.move(hinger_agent.state)
    # print(f"Best move chosen: {best_move}")
    #

    tester()


