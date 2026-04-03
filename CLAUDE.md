# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Multiplayer Snake is a real-time browser-based snake game built with FastAPI and WebSockets. Players control neon pythons on a shared board, competing for high scores while avoiding collisions and poison food. The game features a leaderboard, special power-ups, and instant respawn.

## Architecture

### Server-Side (FastAPI + WebSockets)
- **Entry Point**: `server/main.py` - FastAPI app with WebSocket endpoint at `/ws`
- **Game Loop**: `GameManager` (`server/game/manager.py`) runs a tick-based loop (`settings.tick_rate = 0.12s`) that updates game state and broadcasts to all connected clients
- **State Management**: `GameState` (`server/game/state.py`) holds board, players, and food; `PlayerState` tracks individual player data
- **Core Components**:
  - `Board` (`server/game/board.py`) - Grid with wrap-around boundaries
  - `Snake` (`server/game/snake.py`) - Snake movement, growth, and self‑collision detection
  - `Food` (`server/game/food.py`) - Regular and special food (bonus2, bonus5, poison) with random spawning
- **Configuration**: `server/config.py` contains game settings (board size, tick rate, max players)

### Client-Side (Static HTML/JS)
- **Frontend**: `client/static/index.html`, `styles.css`, `app.js`
- **Communication**: WebSocket connection to `/ws` with JSON messages for direction changes and respawns
- **Rendering**: Canvas‑based snake and food drawing with neon visual effects
- **Controls**: Keyboard (WASD/arrows) and on‑screen buttons

### Data Flow
1. Client connects via WebSocket with optional player name
2. `GameManager.register()` creates a player, starts game loop if first player
3. Each tick (`_step()`):
   - Snakes move according to pending direction
   - Check collisions (walls, self, other snakes, poison food)
   - Handle food consumption and score updates
   - Spawn new food if needed
4. Updated game state broadcast to all clients
5. Client renders snakes, food, leaderboard, and timer

## Development Commands

### Environment Setup
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Running the Server
```bash
uvicorn server.main:app --reload
```
- Server runs on `http://localhost:8000` by default
- WebSocket endpoint: `ws://localhost:8000/ws`
- Static frontend served at `/client/static/`
- Custom host/port: `uvicorn server.main:app --host 0.0.0.0 --port 8001`

### Testing
```bash
pytest
```
- Tests located in `tests/`
- Current test: `test_snake.py` (basic snake movement and growth)
- Run a specific test: `pytest tests/test_snake.py::test_snake_moves_forward`

### Linting & Formatting
No linter configuration present. Suggested setup:
```bash
pip install black isort flake8 mypy
black .
isort .
flake8
mypy server/
```

## Key Components & Patterns

### Player Identification
- Each player receives a unique `player_id` (UUID)
- Player names can be provided via `?name=` query param; fallback to funny names (`FUNNY_NAMES` list)
- Colors assigned from `PLAYER_COLORS` palette, avoiding duplicates

### Food System
- **Regular food**: Always maintains at least 3 on board, worth 1 point
- **Special food**: Spawns after 8–10 regular foods eaten, random type:
  - `bonus2` (+2 points, weight 0.5)
  - `bonus5` (+5 points, weight 0.3)
  - `poison` (instant elimination, weight 0.2)
- Special food expires after `special_ttl` (10 seconds)

### Collision & Elimination
- Wall collision (only if `wrap=False` – currently always `True`)
- Self‑collision
- Head‑on collision with any other snake segment
- Poison food consumption
- Eliminated players can respawn immediately via `respawn` message

### Leaderboard
- Tracks best scores per player across sessions (`best_scores` dict)
- Top 5 players displayed in `leaderboard_snapshot()`
- Scores updated after elimination and each tick

### Timing
- Game timer runs only when at least one player is connected
- Elapsed time broadcast to clients and displayed as MM:SS

## Client-Server Protocol

### WebSocket Messages (Client → Server)
- `{"type": "direction", "payload": "up"|"down"|"left"|"right"}`
- `{"type": "respawn"}`

### WebSocket Messages (Server → Client)
- `{"type": "welcome", "playerId": "..."}`
- `{"type": "state", "players": [...], "food": [...], "leaderboard": [...], "elapsed": ..., "events": {...}}`
- `{"type": "eliminated"}`
- `{"type": "respawned", "playerId": "..."}`

## Configuration Options (`server/config.py`)
- `board_width`, `board_height`: Grid dimensions (default 60×40)
- `tick_rate`: Game loop interval in seconds (default 0.12)
- `max_players`: Maximum concurrent players (default 8)
- `host`, `port`: Server binding

## Notes
- The board wraps around edges (`wrap=True`)
- Snake direction changes are buffered (`pending_direction`) to prevent 180‑degree turns in same tick
- Food positions cannot overlap snakes or other food
- Player state is preserved across deaths (name, color, best score) until disconnect
- Frontend uses local storage to remember player name