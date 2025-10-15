from fastapi import FastAPI
from models import User

app = FastAPI()

user = User(name="John Doe", id=1)

@app.get("/")
async def read_root():
    return {"message": "Добро пожаловать в моё приложение FastAPI!"}

@app.get("/users")
async def get_users():
    return [user]