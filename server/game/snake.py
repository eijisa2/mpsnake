from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from .board import Position


DIRECTION_DELTAS = {
    "up": Position(0, -1),
    "down": Position(0, 1),
    "left": Position(-1, 0),
    "right": Position(1, 0),
}


@dataclass
class Snake:
    body: List[Position]
    direction: str
    grow_segments: int = 0

    def head(self) -> Position:
        return self.body[0]

    def set_direction(self, direction: str) -> None:
        if direction in DIRECTION_DELTAS:
            self.direction = direction

    def move(self, normalize) -> None:
        delta = DIRECTION_DELTAS[self.direction]
        head = self.head()
        new_head = normalize(Position(head.x + delta.x, head.y + delta.y))
        self.body.insert(0, new_head)

        if self.grow_segments > 0:
            self.grow_segments -= 1
        else:
            self.body.pop()

    def grow(self, amount: int = 1) -> None:
        self.grow_segments += amount

    def collides_with_self(self) -> bool:
        return self.head().to_tuple() in {pos.to_tuple() for pos in self.body[1:]}
