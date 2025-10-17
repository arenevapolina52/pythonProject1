from fastapi import FastAPI, HTTPException, Response, Request
from pydantic import BaseModel
import uuid

app = FastAPI()

class LoginData(BaseModel):
    username: str
    password: str

@app.post("/login")
async def login(data: LoginData, response: Response):
    if data.username == "user123" and data.password == "password123":
        token = str(uuid.uuid4())
        response.set_cookie(key="session_token", value=token, secure=True, httponly=True)
        return {"message": "Login successful"}
    else:
        raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/user")
async def get_user(request: Request):
    token = request.cookies.get("session_token")
    if token:
        return {"username": "user123", "email": "user@example.com"}
    else:
        raise HTTPException(status_code=401, detail="Unauthorized")
