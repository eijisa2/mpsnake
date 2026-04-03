import random
from dataclasses import dataclass
from typing import Iterable

from .board import Position


@dataclass(frozen=True)
class Food:
    position: Position
    kind: str
    spawned_at: float


def random_position(width: int, height: int, occupied: Iterable[Position]) -> Position:
    occupied_set = {pos.to_tuple() for pos in occupied}
    while True:
        candidate = Position(random.randrange(width), random.randrange(height))
        if candidate.to_tuple() not in occupied_set:
            return candidate
