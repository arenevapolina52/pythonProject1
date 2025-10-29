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
    genre: str

class User(BaseModel):
    username: str
    id: int
    role: str

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str