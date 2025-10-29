from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from datetime import datetime, timedelta
from pydantic import BaseModel

class LoginRequest(BaseModel):
    username: str
    password: str

def authenticate_user(username: str, password: str) -> bool:
    valid_users = {"admin": "pass", "user1": "pass", "guest1": "pass"}
    return username in valid_users and valid_users[username] == password

SECRET_KEY = "your_secret_key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

security = HTTPBearer()

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        role: str = payload.get("role")
        if username is None or role is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return {"username": username, "role": role}
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

def admin_only(user: dict = Depends(verify_token)):
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return user

def user_or_admin(user: dict = Depends(verify_token)):
    if user["role"] not in ["user", "admin"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return user

def any_authenticated(user: dict = Depends(verify_token)):
    return user

roles = {"admin": "admin", "user1": "user", "guest1": "guest"}

resources = [{"id": 1, "name": "resource1"}]

app = FastAPI()

@app.post("/login")
async def login(request: LoginRequest):
    if authenticate_user(request.username, request.password):
        role = roles.get(request.username, "guest")
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": request.username, "role": role}, expires_delta=access_token_expires
        )
        return {"access_token": access_token, "token_type": "bearer"}
    else:
        raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/protected_resource")
async def protected_resource(user: dict = Depends(user_or_admin)):
    return {"message": f"Hello, {user['username']}! You have access to the protected resource."}

@app.get("/read_resource")
async def read_resource(user: dict = Depends(any_authenticated)):
    return {"resources": resources}

@app.post("/create_resource")
async def create_resource(name: str, user: dict = Depends(admin_only)):
    new_id = len(resources) + 1
    resources.append({"id": new_id, "name": name})
    return {"message": "Resource created", "resource": resources[-1]}

@app.put("/update_resource/{id}")
async def update_resource(id: int, name: str, user: dict = Depends(user_or_admin)):
    for res in resources:
        if res["id"] == id:
            res["name"] = name
            return {"message": "Resource updated", "resource": res}
    raise HTTPException(status_code=404, detail="Resource not found")

@app.delete("/delete_resource/{id}")
async def delete_resource(id: int, user: dict = Depends(admin_only)):
    for i, res in enumerate(resources):
        if res["id"] == id:
            del resources[i]
            return {"message": "Resource deleted"}
    raise HTTPException(status_code=404, detail="Resource not found")
