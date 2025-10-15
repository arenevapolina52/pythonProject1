from pydantic import BaseModel

class User(BaseModel):
    name: str
    id: int

class Feedback(BaseModel):
    name: str
    message: str

class Movietop(BaseModel):
    name: str
    id: int
    cost: int
    director: str
