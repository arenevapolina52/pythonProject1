from pydantic import BaseModel
from typing import Optional
from datetime import datetime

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
    name: str
    id: int

class LoginRequest(BaseModel):
    username: str
    password: str

class SessionData(BaseModel):
    user_data: dict
    created_at: datetime
    expires_at: datetime
    last_accessed: datetime

class UserProfileResponse(BaseModel):
    user_profile: dict
    session_info: dict
    movies: list
    movies_count: int