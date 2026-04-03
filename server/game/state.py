import random
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .board import Board, Position
from .food import Food, random_position
from .snake import Snake, DIRECTION_DELTAS


PLAYER_COLORS = [
    "#F94144",
    "#F3722C",
    "#F9C74F",
    "#90BE6D",
    "#43AA8B",
    "#277DA1",
    "#5E60CE",
    "#6930C3",
    "#64DFDF",
    "#80FFDB",
]

FUNNY_NAMES = [
    "Cosmic Otter",
    "Turbo Llama",
    "Sneaky Gecko",
    "Laser Penguin",
    "Pixel Yak",
    "Galactic Mole",
    "Wiggly Puffin",
    "Captain Sloth",
    "Rogue Alpaca",
    "Quantum Duck",
    "Neon Walrus",
    "Stellar Panda",
    "Disco Ferret",
    "Rocket Hedgehog",
    "Fuzzy Narwhal",
    "Mystic Raccoon",
    "Glitchy Tiger",
    "Hyper Fox",
    "Orbit Seal",
    "Funky Koala",
]


@dataclass
class PlayerState:
    player_id: str
    color: str
    name: str
    snake: Snake
    pending_direction: str = "right"
    score: int = 0


@dataclass
class GameState:
    board: Board
    foods: List[Food] = field(default_factory=list)
    players: Dict[str, PlayerState] = field(default_factory=dict)

    def spawn_player(
        self,
        *,
        player_id: Optional[str] = None,
        preferred_name: Optional[str] = None,
        preferred_color: Optional[str] = None,
    ) -> PlayerState:
        player_id = player_id or str(uuid.uuid4())
        color = self._next_color(preferred_color)
        name = self._next_name(preferred_name)
        start_pos = Position(self.board.width // 2, self.board.height // 2)
        snake = Snake([start_pos], "right")
        snake.grow(2)
        player = PlayerState(
            player_id=player_id,
            color=color,
            name=name,
            snake=snake,
        )
        self.players[player_id] = player
        return player

    def _next_color(self, preferred: Optional[str]) -> str:
        used = {player.color for player in self.players.values()}
        if preferred and preferred not in used:
            return preferred
        for color in PLAYER_COLORS:
            if color not in used:
                return color
        return random.choice(PLAYER_COLORS)

    def _next_name(self, preferred: Optional[str]) -> str:
        if preferred:
            name = preferred.strip()
            if name:
                return name[:24]
        return self._generate_funny_name()

    def _generate_funny_name(self) -> str:
        used = {player.name for player in self.players.values()}
        for name in FUNNY_NAMES:
            if name not in used:
                return name
        return f"Guest-{random.randint(1000, 9999)}"

    def remove_player(self, player_id: str) -> Optional[PlayerState]:
        return self.players.pop(player_id, None)

    def occupied_positions(self) -> List[Position]:
        positions: List[Position] = []
        for player in self.players.values():
            positions.extend(player.snake.body)
        return positions

    def ensure_food(
        self,
        minimum: int = 3,
        spawned_at: float = 0.0,
        occupied: Optional[List[Position]] = None,
    ) -> None:
        occupied_positions = list(occupied) if occupied is not None else self.occupied_positions()
        while len(self.foods) < minimum:
            position = random_position(
                self.board.width,
                self.board.height,
                occupied_positions,
            )
            self.foods.append(Food(position=position, kind="regular", spawned_at=spawned_at))
            occupied_positions.append(position)

    def set_player_direction(self, player_id: str, direction: str) -> None:
        player = self.players.get(player_id)
        if not player or direction not in DIRECTION_DELTAS:
            return
        current = player.snake.direction
        opposite = {
            "up": "down",
            "down": "up",
            "left": "right",
            "right": "left",
        }
        if direction != opposite[current]:
            player.pending_direction = direction
