#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hinger Project
Coursework 001 for: CMP-6058A Artificial Intelligence

Task 4: The core code for the GUI of the Game.

@author: A6 (NAIHAO GE 100517154, JIAYU JIANG 100529404, and ZHICHENG LU 100529435)
This Task was completed by JIAYU JIANG and zhicheng lu.
@date:   28/10/2025
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from a4_game import HingerGame, random_grid
import sys, io, os, json, random


class GameUI(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.master.title("Hinger Game")
        self.pack(fill=tk.BOTH, expand=True)

        # 设置16:9窗口并居中 set a 16:9 window and make it centered
        self.master.update_idletasks()
        w, h = 1200, 675
        sw, sh = self.master.winfo_screenwidth(), self.master.winfo_screenheight()
        x, y = (sw - w) // 2, (sh - h) // 2
        self.master.geometry(f"{w}x{h}+{x}+{y}")
        self.master.resizable(True, True)

        # 状态变量 set some variable about the state
        self.agent_mode = tk.StringVar(self, value="alphabeta")
        self.mode_var = tk.StringVar(self, value="Human vs AI")
        self.full_one_mode = tk.BooleanVar(value=True)
        self.after_id = None
        self.autoplay = False
        self.move_history = []
        self.human_move_pending = False
        self._ai_turn = False

        # 日志重定向 get the log
        self.log_buffer = io.StringIO()
        sys.stdout = self
        self.log_visible = False

        # 启动画面：标题与作者 for the screen of start. show the title
        self.start_label = tk.Label(
            self, text="HINGER GAME",
            font=("Georgia", 48, "bold italic"),
            fg="#2C3E50"
        )
        self.start_label.place(relx=0.5, rely=0.45, anchor="center")

        # set the author name
        self.author_label = tk.Label(
            self, text="by Group A6",
            font=("Georgia", 16, "italic"),
            fg="#888888"
        )
        self.author_label.place(relx=0.5, rely=0.58, anchor="center")

        self.start_label.attributes = {"alpha": 0.0}
        self.author_label.attributes = {"alpha": 0.0}

        self.fade_in_title()  # 动画启动

    # 标题淡入动画 show the title slowly
    def fade_in_title(self, step=0):
        alpha = step / 120
        if alpha <= 1.0:
            # 标题从白 → 黑
            gray = int(255 * (1 - alpha))
            color = f"#{gray:02x}{gray:02x}{gray:02x}"
            self.start_label.config(fg=color)
            # 作者文字从浅灰 → 深灰
            a_gray = int(180 * (1 - alpha))
            self.author_label.config(fg=f"#{a_gray:02x}{a_gray:02x}{a_gray:02x}")
            self.after(3, lambda: self.fade_in_title(step + 1))
        else:
            self.after(400, self.open_size_dialog)

    # 弹窗输入行列 make an open window to let you set the board size
    def open_size_dialog(self):
        dialog = tk.Toplevel(self.master)
        dialog.title("Set Board Size")
        dialog.attributes("-topmost", True)
        dialog.grab_set()

        dw, dh = 320, 200
        sw, sh = dialog.winfo_screenwidth(), dialog.winfo_screenheight()
        dialog.geometry(f"{dw}x{dh}+{(sw-dw)//2}+{(sh-dh)//2}")

        ttk.Label(dialog, text="Board Rows (m):", font=("Segoe UI", 11)).grid(row=0, column=0, padx=10, pady=10, sticky="e")
        m_entry = ttk.Entry(dialog, width=8)
        m_entry.insert(0, "4")
        m_entry.grid(row=0, column=1, padx=5, pady=10)

        ttk.Label(dialog, text="Board Cols (n):", font=("Segoe UI", 11)).grid(row=1, column=0, padx=10, pady=5, sticky="e")
        n_entry = ttk.Entry(dialog, width=8)
        n_entry.insert(0, "4")
        n_entry.grid(row=1, column=1, padx=5, pady=5)

        ttk.Checkbutton(dialog, text="Start with Full-1 Grid", variable=self.full_one_mode).grid(
            row=2, column=0, columnspan=2, pady=5
        )

        def confirm():
            try:
                self.m_size = max(1, min(15, int(m_entry.get())))
                self.n_size = max(1, min(15, int(n_entry.get())))
            except ValueError:
                self.m_size, self.n_size = 4, 4
            dialog.destroy()
            self.build_game_ui()

        # band the confirm func
        ttk.Button(dialog, text="Confirm", command=confirm).grid(row=3, column=0, columnspan=2, pady=10)

    # 构建主界面 to bulid the main interface
    def build_game_ui(self):
        if self.full_one_mode.get():
            grid = [[1 for _ in range(self.n_size)] for _ in range(self.m_size)]
            print("[Info] Using full-1 grid start.")
        else:
            grid = random_grid(self.m_size, self.n_size)

        self.game = HingerGame(grid)
        self.game.set_agents(self.mode_var.get())

        self.start_label.destroy()
        self.author_label.destroy()
        self.build_topbar()
        self.build_board()
        self.build_status()
        self.build_log_area()
        self.refresh_board()
        self.stat_var.set("Ready to play!")

    # 日志输出 to print log
    def write(self, text):
        self.log_buffer.write(text)
        if hasattr(self, "log_text") and self.log_visible:
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, text)
            self.log_text.see(tk.END)
            self.log_text.config(state=tk.DISABLED)

    # to bulid the log area below the board
    def build_log_area(self):
        self.log_frame = ttk.Frame(self)
        self.log_frame.pack(side=tk.BOTTOM, fill=tk.X)
        ttk.Button(self.log_frame, text="Show Log", command=self.toggle_log).pack(side=tk.LEFT, padx=10, pady=4)
        self.log_text = scrolledtext.ScrolledText(self.log_frame, height=8, wrap=tk.WORD, font=("Consolas", 10))
        self.log_text.insert(tk.END, "=== Console Log ===\n")
        self.log_text.config(state=tk.DISABLED)
        self.log_text.pack_forget()

    def toggle_log(self):
        if self.log_visible:
            self.log_text.pack_forget()
            self.log_visible = False
        else:
            self.log_text.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=False)
            self.log_visible = True
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, "\n[Log opened]\n")
            self.log_text.config(state=tk.DISABLED)
            self.log_text.see(tk.END)

    # 顶部工具栏 to build the top of tool bar
    def build_topbar(self):
        bar = ttk.Frame(self)
        bar.pack(side=tk.TOP, fill=tk.X, padx=10, pady=8)
        ttk.Label(bar, text="Play Mode:").pack(side=tk.LEFT)
        cmb = ttk.Combobox(bar, textvariable=self.mode_var,
                           values=["Human vs Human", "Human vs AI", "AI vs AI"],
                           width=16, state="readonly")
        cmb.pack(side=tk.LEFT, padx=6)
        cmb.bind("<<ComboboxSelected>>", lambda e: self.game.set_agents(self.mode_var.get()))

        ttk.Button(bar, text="Start / Reset", command=self.reset_game).pack(side=tk.LEFT, padx=6)
        ttk.Label(bar, text="Agent:").pack(side=tk.LEFT)
        ttk.Combobox(bar, textvariable=self.agent_mode,
                     values=["minimax", "alphabeta"], width=10, state="readonly").pack(side=tk.LEFT, padx=6)
        ttk.Checkbutton(bar, text="Full-1 Start", variable=self.full_one_mode).pack(side=tk.LEFT, padx=10)

        self.btn_auto = ttk.Button(bar, text="Auto ▶", command=self.toggle_autoplay)
        self.btn_auto.pack(side=tk.LEFT, padx=6)
        self.btn_step = ttk.Button(bar, text="Step ⏭", command=self.step_ai_once)
        self.btn_step.pack(side=tk.LEFT, padx=6)

    # 棋盘区域 the board
    def build_board(self):
        self.board_frame = ttk.Frame(self)
        self.board_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.cell_btns = []
        self.recreate_board_buttons()

    # 状态栏 the state bar
    def build_status(self):
        sb = ttk.Frame(self)
        sb.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=6)
        self.turn_var = tk.StringVar()
        self.stat_var = tk.StringVar(value="Ready.")
        ttk.Label(sb, textvariable=self.turn_var).pack(side=tk.LEFT)
        ttk.Label(sb, textvariable=self.stat_var).pack(side=tk.RIGHT, padx=10)

    # 控制状态 the control button: auto/step
    def set_controls_state(self, state):
        if hasattr(self, "btn_auto"):
            self.btn_auto.config(state=state)
        if hasattr(self, "btn_step"):
            self.btn_step.config(state=state)
        if hasattr(self, "cell_btns"):
            for row in self.cell_btns:
                for b in row:
                    b.config(state=state)

    # 重置游戏 to reset the game
    def reset_game(self):
        if self.full_one_mode.get():
            grid = [[1 for _ in range(self.n_size)] for _ in range(self.m_size)]
        else:
            grid = random_grid(self.m_size, self.n_size)
        self.game = HingerGame(grid)
        self.game.set_agents(self.mode_var.get())
        self.recreate_board_buttons()
        self.refresh_board()
        self.human_move_pending = False
        self.autoplay = False
        self.after_id = None
        self.move_history.clear()
        self.set_controls_state("normal")
        self.stat_var.set("New game started.")

    # 执行落子 to request AI/Human for moving
    def apply_move(self, r, c):
        if self.game.game_over:
            return
        mode = self.mode_var.get()
        cur_player = self.game.current_name()

        if mode == "Human vs AI" and not self._ai_turn and self.game.cur == 1:
            print("[Info] It's AI's turn — wait or click Step AI.")
            return

        if mode == "Human vs AI" and not self._ai_turn and self.game.cur == 0:
            if self.human_move_pending:
                print("[Warn] Double click — undo previous human move.")
                self.game.state.grid = [row[:] for row in self.prev_grid]
                self.refresh_board()
            self.human_move_pending = True
            self.prev_grid = [row[:] for row in self.game.state.grid]
        else:
            self.prev_grid = [row[:] for row in self.game.state.grid]

        try:
            hit = self.game.apply_move(r, c)
        except ValueError:
            messagebox.showinfo("Illegal move", f"{cur_player} made an illegal move.")
            self.end_game(self.game.opponent_name())
            return

        self.move_history.append({"player": cur_player, "row": r, "col": c, "hit": hit,
                                  "grid": [row[:] for row in self.game.state.grid]})
        self.refresh_board()

        # 评分与胜率估计 socore for every move and winrate cal
        scoreA, scoreB = self.evaluate_state(self.game.state)
        win_prob = round(scoreA / (scoreA + scoreB + 1e-5), 3)
        print(f"[Eval] {self.game.nameA}={scoreA:.2f}, {self.game.nameB}={scoreB:.2f} → WinRate(A)={win_prob*100:.1f}%")

        # if draw
        if hit or self.game.is_draw():
            msg = "Draw." if self.game.is_draw() else f"{cur_player} hit a hinger!"
            messagebox.showinfo("Game Over", msg)
            self.save_move_history()
            self.end_game(cur_player if not self.game.is_draw() else None)
            return

        if mode == "Human vs AI":
            if self._ai_turn:
                self.game.switch_turn()
                self._ai_turn = False
                self.human_move_pending = False
            else:
                print("[Info] Human done, waiting AI...")
                self.update_turn_label()
                return
        else:
            self.game.switch_turn()

        self.update_turn_label()
        if mode == "AI vs AI" and not self.game.game_over:
            self.schedule_ai_step()

    # AI 落子 to request AI for moving
    def ai_move_once(self):
        if self.game.game_over:
            return
        self.game.set_agents(self.mode_var.get())
        self._ai_turn = True
        if self.game.cur == 0:
            self.game.switch_turn()
            self.update_turn_label()
        move = self.game.ai_decide_move(self.agent_mode.get())
        if move:
            self.apply_move(*move)
        else:
            print("[Warn] AI returned no move.")
        self._ai_turn = False

    # 自动对战控制 auto game control func
    def schedule_ai_step(self):
        if self.after_id:
            self.after_cancel(self.after_id)
        if self.game.game_over:
            print("[Info] Game over, auto stopped.")
            self.autoplay = False
            self.set_controls_state("normal")
            return
        self.after_id = self.after(600, self.ai_move_once)

    def toggle_autoplay(self):
        self.autoplay = not self.autoplay
        if self.autoplay:
            print("[Info] Auto-play started.")
            self.set_controls_state("disabled")
            self.schedule_ai_step()
        else:
            print("[Info] Auto-play stopped.")
            self.set_controls_state("normal")

    def step_ai_once(self):
        mode = self.mode_var.get()
        if mode == "Human vs AI":
            if self.human_move_pending or self.game.cur == 1:
                self.ai_move_once()
            else:
                print("[Info] Step ignored — human hasn't moved yet.")
        elif mode == "AI vs AI":
            self.ai_move_once()
        else:
            print("[Info] Step ignored — not AI mode.")

    # 棋盘刷新与正方格修正
    def recreate_board_buttons(self):
        for w in self.board_frame.winfo_children():
            w.destroy()
        self.cell_btns.clear()
        for r in range(self.game.state.m):
            row_btns = []
            for c in range(self.game.state.n):
                b = tk.Button(self.board_frame, width=4, height=2,
                              font=("Consolas", 14, "bold"),
                              command=lambda r=r, c=c: self.apply_move(r, c))
                b.grid(row=r, column=c, padx=2, pady=2, sticky="nsew")
                row_btns.append(b)
            self.cell_btns.append(row_btns)

        self.board_frame.grid_propagate(False)
        for r in range(self.game.state.m):
            self.board_frame.grid_rowconfigure(r, weight=1)
        for c in range(self.game.state.n):
            self.board_frame.grid_columnconfigure(c, weight=1)
        self.board_frame.bind("<Configure>", self._resize_cells)

    def _resize_cells(self, event):
        cell_size = min(event.width // self.game.state.n, event.height // self.game.state.m)
        for r in range(self.game.state.m):
            for c in range(self.game.state.n):
                self.cell_btns[r][c].config(width=max(1, cell_size // 15), height=max(1, cell_size // 35))

    # 刷新棋盘
    def refresh_board(self):
        moved = getattr(self.game.state, "cell_index_moved", None)
        for r in range(self.game.state.m):
            for c in range(self.game.state.n):
                v = self.game.state.grid[r][c]
                b = self.cell_btns[r][c]
                b.config(text=str(v))
                if v == 0:
                    b.config(bg="#efefef", state=tk.DISABLED)
                else:
                    b.config(bg="#ffffff", state=tk.NORMAL)
                if moved == (r, c):
                    b.config(bg="#d0ffd0")
        self.update_turn_label()

    def update_turn_label(self):
        self.turn_var.set(f"Turn: {self.game.current_name()}")

    # 游戏结束与重新开始 to set an open window to remind play again
    def end_game(self, winner):
        self.game.game_over = True
        msg = f"Winner: {winner}" if winner else "Draw."
        self.stat_var.set(msg)
        self.set_controls_state("disabled")
        for row in self.cell_btns:
            for b in row:
                b.config(state=tk.DISABLED)

        again = messagebox.askyesno("Play Again?", f"{msg}\n\nDo you want to play again?")
        if again:
            self.reset_game()
        else:
            print("[Info] Game ended. Replay saved.")

    # to save the move history to local as JSON
    def save_move_history(self):
        os.makedirs("replays", exist_ok=True)
        fname = os.path.join("replays", "hinger_moves.json")
        with open(fname, "w", encoding="utf-8") as f:
            json.dump(self.move_history, f, indent=2)
        print(f"[Info] Move history saved to {fname}")

    # 模拟评估函数 simple evalute func
    def evaluate_state(self, state):
        # 基础特征
        total_cells = state.m * state.n
        active = sum(v > 0 for row in state.grid for v in row)
        regions = state.numRegions()
        hingers = state.numHingers()

        # 安全性评分：区域少、hinger 少、激活格少 → 分高
        raw = 1 / (1 + regions + hingers) + 0.01 * (1 / (active + 1))

        # 归一化到 0–100
        scoreA = min(100, max(0, raw * 100))
        scoreB = 100 - scoreA

        return scoreA, scoreB


if __name__ == "__main__":
    root = tk.Tk()
    app = GameUI(root)
    root.mainloop()
