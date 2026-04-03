from dataclasses import dataclass


@dataclass(frozen=True)
class Position:
    x: int
    y: int

    def to_tuple(self) -> tuple[int, int]:
        return self.x, self.y


class Board:
    def __init__(self, width: int, height: int, wrap: bool = True) -> None:
        self.width = width
        self.height = height
        self.wrap = wrap

    def normalize(self, pos: Position) -> Position:
        if not self.wrap:
            return pos
        return Position(pos.x % self.width, pos.y % self.height)

    def in_bounds(self, pos: Position) -> bool:
        if self.wrap:
            return True
        return 0 <= pos.x < self.width and 0 <= pos.y < self.height
