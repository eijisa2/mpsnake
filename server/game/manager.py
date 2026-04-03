import asyncio
import random
import time
from typing import Dict, List

from fastapi import WebSocket

from ..config import settings
from .board import Board, Position
from .food import Food, random_position
from .state import GameState, PlayerState


class GameManager:
    def __init__(self) -> None:
        self.state = GameState(Board(settings.board_width, settings.board_height))
        self.connections: Dict[str, WebSocket] = {}
        self.profiles: Dict[str, Dict[str, str]] = {}
        self.best_scores: Dict[str, int] = {}
        self.pending_events: Dict[str, str] = {}
        self.regular_eaten = 0
        self.next_special_at = random.randint(8, 10)
        self.special_ttl = 10.0
        self._loop_task: asyncio.Task | None = None
        self._lock = asyncio.Lock()
        self.start_time: float | None = None
        self.elapsed_total = 0.0
        self.leaderboard_size = 5

    async def start(self) -> None:
        if not self._loop_task:
            self._loop_task = asyncio.create_task(self._game_loop())

    async def register(self, websocket: WebSocket, player_name: str | None = None) -> str:
        await websocket.accept()
        async with self._lock:
            if not self.state.players:
                self.elapsed_total = 0.0
                self.start_time = time.monotonic()
                self.regular_eaten = 0
                self.next_special_at = random.randint(8, 10)
            player = self.state.spawn_player(preferred_name=player_name)
            self.connections[player.player_id] = websocket
            self.profiles[player.player_id] = {"name": player.name, "color": player.color}
            self.best_scores.setdefault(player.player_id, 0)
            self._ensure_regular_food()
        await websocket.send_json({"type": "welcome", "playerId": player.player_id})
        await self.broadcast_state()
        return player.player_id

    async def unregister(self, player_id: str) -> None:
        async with self._lock:
            removed = self.state.remove_player(player_id)
            if removed:
                self._record_best_score(removed)
            self.connections.pop(player_id, None)
            if not self.state.players:
                self._stop_timer()
        await self.broadcast_state()

    async def handle_direction(self, player_id: str, direction: str) -> None:
        async with self._lock:
            self.state.set_player_direction(player_id, direction)

    async def handle_respawn(self, player_id: str) -> None:
        async with self._lock:
            if player_id in self.state.players:
                return
            profile = self.profiles.get(player_id)
            if not profile:
                return
            if not self.state.players:
                self.elapsed_total = 0.0
                self.start_time = time.monotonic()
                self.regular_eaten = 0
                self.next_special_at = random.randint(8, 10)
            player = self.state.spawn_player(
                player_id=player_id,
                preferred_name=profile.get("name"),
                preferred_color=profile.get("color"),
            )
            self.profiles[player_id]["color"] = player.color
            self.best_scores.setdefault(player_id, 0)
            self._ensure_regular_food()
        await self.broadcast_state()
        websocket = self.connections.get(player_id)
        if websocket:
            await websocket.send_json({"type": "respawned", "playerId": player_id})

    async def broadcast_state(self) -> None:
        payload = {
            "type": "state",
            "players": [
                {
                    "id": pid,
                    "color": player.color,
                    "name": player.name,
                    "score": player.score,
                    "body": [pos.to_tuple() for pos in player.snake.body],
                }
                for pid, player in self.state.players.items()
            ],
            "food": [
                {
                    "pos": food.position.to_tuple(),
                    "kind": food.kind,
                }
                for food in self.state.foods
            ],
            "boardSize": {
                "width": self.state.board.width,
                "height": self.state.board.height,
            },
            "leaderboard": self._leaderboard_snapshot(),
            "elapsed": self._current_elapsed(),
            "events": self.pending_events,
        }
        for player_id, websocket in list(self.connections.items()):
            try:
                await websocket.send_json(payload)
            except Exception:
                await self.unregister(player_id)
        self.pending_events = {}

    async def _game_loop(self) -> None:
        while True:
            await asyncio.sleep(settings.tick_rate)
            async with self._lock:
                eliminated = self._step()
            await self.broadcast_state()
            if eliminated:
                await self._notify_eliminations(eliminated)

    async def _notify_eliminations(self, eliminated: list[str]) -> None:
        for player_id in eliminated:
            websocket = self.connections.get(player_id)
            if websocket:
                try:
                    await websocket.send_json({"type": "eliminated"})
                except Exception:
                    await self.unregister(player_id)

    def _step(self) -> list[str]:
        board = self.state.board
        now = time.monotonic()
        eaten: list[Food] = []
        eliminated: list[str] = []

        def eliminate(pid: str) -> None:
            removed = self.state.remove_player(pid)
            if removed:
                self._record_best_score(removed)
                eliminated.append(pid)

        self._remove_expired_specials(now)

        for player in list(self.state.players.values()):
            player.snake.set_direction(player.pending_direction)
            player.snake.move(board.normalize)

            if not board.in_bounds(player.snake.head()):
                eliminate(player.player_id)
                continue

            if player.snake.collides_with_self():
                eliminate(player.player_id)
                continue

            head_tuple = player.snake.head().to_tuple()
            for other in self.state.players.values():
                if other.player_id == player.player_id:
                    continue
                if head_tuple in {pos.to_tuple() for pos in other.snake.body}:
                    eliminate(player.player_id)
                    break

        for player in list(self.state.players.values()):
            head_tuple = player.snake.head().to_tuple()
            for food in list(self.state.foods):
                if food.position.to_tuple() != head_tuple:
                    continue
                if food.kind == "poison":
                    self._queue_event(player.player_id, "poison")
                    eaten.append(food)
                    eliminate(player.player_id)
                    break
                score_gain = self._score_for_food(food.kind)
                player.snake.grow()
                player.score += score_gain
                eaten.append(food)
                if food.kind == "regular":
                    self.regular_eaten += 1
                self._queue_event(player.player_id, food.kind)
                break
        for food in eaten:
            self.state.foods.remove(food)
        self._record_active_scores()
        self._ensure_regular_food()
        self._maybe_spawn_special(now)
        if not self.state.players:
            self._stop_timer()
        return eliminated

    def _record_best_score(self, player: PlayerState | None) -> None:
        if not player:
            return
        best = self.best_scores.get(player.player_id, 0)
        if player.score > best:
            self.best_scores[player.player_id] = player.score

    def _record_active_scores(self) -> None:
        for player in self.state.players.values():
            self._record_best_score(player)

    def _leaderboard_snapshot(self) -> List[Dict[str, object]]:
        ranking = sorted(
            self.best_scores.items(),
            key=lambda item: item[1],
            reverse=True,
        )
        top_entries: List[Dict[str, int]] = []
        for player_id, score in ranking[: self.leaderboard_size]:
            profile = self.profiles.get(player_id)
            if not profile:
                continue
            top_entries.append(
                {
                    "name": profile.get("name", "Unknown"),
                    "score": score,
                }
            )
        return top_entries

    def _current_elapsed(self) -> float:
        if self.start_time is None:
            return self.elapsed_total
        return self.elapsed_total + (time.monotonic() - self.start_time)

    def _stop_timer(self) -> None:
        if self.start_time is not None:
            self.elapsed_total += time.monotonic() - self.start_time
            self.start_time = None

    def _queue_event(self, player_id: str, event: str) -> None:
        self.pending_events[player_id] = event

    def _score_for_food(self, kind: str) -> int:
        if kind == "bonus2":
            return 2
        if kind == "bonus5":
            return 5
        return 1

    def _ensure_regular_food(self) -> None:
        now = time.monotonic()
        occupied = self._occupied_positions()
        self.state.ensure_food(minimum=3, spawned_at=now, occupied=occupied)

    def _occupied_positions(self) -> List[Position]:
        positions = self.state.occupied_positions()
        positions.extend([food.position for food in self.state.foods])
        return positions

    def _maybe_spawn_special(self, now: float) -> None:
        if self._has_special_food():
            return
        if self.regular_eaten < self.next_special_at:
            return
        kind = random.choices(
            ["bonus2", "bonus5", "poison"],
            weights=[0.5, 0.3, 0.2],
            k=1,
        )[0]
        self._spawn_food(kind, now)
        self.regular_eaten = 0
        self.next_special_at = random.randint(8, 10)

    def _spawn_food(self, kind: str, now: float) -> None:
        position = random_position(
            self.state.board.width,
            self.state.board.height,
            self._occupied_positions(),
        )
        self.state.foods.append(Food(position=position, kind=kind, spawned_at=now))

    def _has_special_food(self) -> bool:
        return any(food.kind != "regular" for food in self.state.foods)

    def _remove_expired_specials(self, now: float) -> None:
        self.state.foods = [
            food
            for food in self.state.foods
            if food.kind == "regular" or (now - food.spawned_at) <= self.special_ttl
        ]
