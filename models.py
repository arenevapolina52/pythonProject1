from pydantic import BaseModel
from typing import Optional

class Movietop(BaseModel):
    name: str
    id: int
    cost: int
    director: str

class MovieCreate(BaseModel):
    name: str
    director: str
    year: int
    is_oscar_winner: bool
    description: Optional[str] = None