from pydantic import BaseModel


class Settings(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8020
    board_width: int = 60
    board_height: int = 40
    tick_rate: float = 0.12  # seconds
    max_players: int = 8


settings = Settings()
