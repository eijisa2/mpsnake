from server.game.board import Board, Position
from server.game.snake import Snake


def test_snake_moves_forward():
    board = Board(10, 10)
    snake = Snake([Position(2, 2)], "right")
    snake.move(board.normalize)
    assert snake.head().to_tuple() == (3, 2)


def test_snake_grows_after_eating():
    snake = Snake([Position(2, 2)], "right")
    snake.grow(2)
    snake.move(lambda p: p)
    snake.move(lambda p: p)
    assert len(snake.body) == 3
