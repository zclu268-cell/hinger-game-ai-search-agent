# Hinger Game AI Search Agent

Python implementation of a Hinger board game AI with path search, adversarial search, Monte Carlo simulation, gameplay logic, and a Tkinter GUI.

## Highlights

- Implemented board state representation and legal move handling.
- Added BFS, DFS, IDDFS, A*, and safer-path search variants.
- Built AI agents using Minimax, Alpha-Beta pruning, and Monte Carlo simulation.
- Implemented playable game logic and a GUI for visual interaction.
- Included replay artifacts for demonstration and debugging.

## Repository Contents

- `a1_state.py` - board state model and move validation.
- `a2_path.py` - graph/path search algorithms.
- `a3_agent.py` - adversarial and Monte Carlo AI agents.
- `a4_game.py` - core game loop.
- `a4_game_gui.py` - Tkinter GUI.
- `replays/` - small replay examples.

## Quick Start

```bash
python a4_game_gui.py
```

The project uses Python standard library modules for the game and GUI. Tkinter is bundled with most Windows Python installations.

## Tech Stack

Python, Tkinter, BFS, DFS, A*, Minimax, Alpha-Beta pruning, Monte Carlo simulation.
