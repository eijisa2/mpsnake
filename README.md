# Multiplayer Snake 🐍⚡

A FastAPI-based, WebSocket-powered real-time multiplayer Snake game. Experience modern snake gameplay with neon-themed interface, leaderboard, special power-ups, and instant respawn features.

![Multiplayer Snake Game Screenshot 1](mpsnake1.png)
![Multiplayer Snake Game Screenshot 2](mpsnake2.png)

## ✨ Features

- **Real-Time Multiplayer**: WebSocket-based instant communication
- **Neon Graphics**: Canvas-based vibrant interface
- **Special Power-ups**: Bonus (+2/+5 points) and poisonous food
- **Leaderboard**: Top 5 player rankings
- **Instant Respawn**: Rejoin immediately after death
- **Funny Names**: Automatic amusing pilot names
- **Cross-Platform**: Desktop and mobile-friendly controls
- **Time Tracking**: Live game duration display

## 🚀 Quick Start

### Requirements
- Python 3.8+
- pip

### Installation
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment (Linux/Mac)
source .venv/bin/activate

# Activate virtual environment (Windows)
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Running the Server
```bash
# Start server (development mode)
uvicorn server.main:app --reload --port 8020
```

Once the server starts, open [http://localhost:8020](http://localhost:8020) in your browser.

## 🎮 Gameplay

1. **Connect**: Open the game page in your browser
2. **Choose Name**: Select a pilot name or get a random one
3. **Control**: Guide your snake with arrow keys, WASD, or on-screen buttons
4. **Eat Food**: Consume glowing orbs to grow and earn points
5. **Avoid**: Dodge walls, other snakes, and poisonous food
6. **Lead**: Accumulate the highest score to top the leaderboard

## 🍎 Food System

| Food Type | Appearance | Points | Feature |
|-----------|------------|--------|---------|
| **Regular** | 🟡 Yellow | +1 | Always 3 available on board |
| **Bonus (+2)** | 🔵 Blue | +2 | Appears after 8-10 regular foods |
| **Bonus (+5)** | 🟣 Purple | +5 | Rare, high-value |
| **Poison** | 🔴 Red | ⚡ | Instant elimination, beware! |

## 🏆 Leaderboard

The game tracks your highest scores across all sessions. The leaderboard shows each player's best score and updates in real-time.

## ⚙️ Configuration

Modify the following settings in `server/config.py`:

```python
board_width = 60          # Game board width
board_height = 40         # Game board height
tick_rate = 0.12          # Game loop speed (seconds)
max_players = 8           # Maximum concurrent players
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run specific test
pytest tests/test_snake.py::test_snake_moves_forward
```

## 🏗️ Architecture

```
mpsnake/
├── server/               # FastAPI server
│   ├── game/            # Game engine
│   │   ├── board.py     # Game board and position
│   │   ├── snake.py     # Snake movement and growth
│   │   ├── food.py      # Food system
│   │   ├── state.py     # Game state management
│   │   └── manager.py   # Game loop and WebSocket
│   ├── main.py          # FastAPI application entry
│   └── config.py        # Configuration settings
├── client/              # Client side
│   └── static/          # Static files
│       ├── index.html   # Main page
│       ├── styles.css   # Stylesheet
│       └── app.js       # Client JavaScript
├── tests/               # Tests
└── requirements.txt     # Python dependencies
```

## 🔌 WebSocket API

### Client → Server
- `{"type": "direction", "payload": "up|down|left|right"}`
- `{"type": "respawn"}`

### Server → Client
- `{"type": "welcome", "playerId": "..."}`
- `{"type": "state", "players": [...], "food": [...], ...}`
- `{"type": "eliminated"}`
- `{"type": "respawned", "playerId": "..."}`

## 👨‍💻 Development

### Code Style
```bash
# Recommended tools
pip install black isort flake8 mypy

# Formatting
black .
isort .

# Lint checking
flake8

# Type checking
mypy server/
```

## 📝 License

This project is open source. Feel free to develop and contribute!

## 🤝 Contributing

1. Fork the project
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request
