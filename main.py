from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Response, Request, Depends
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from models import Movietop, MovieCreate, User, LoginRequest
import uvicorn
import os
import shutil
from typing import List
from pathlib import Path
import uuid
from datetime import datetime, timedelta
import jwt

app = FastAPI(title="Movie API", description="API для информации о фильмах")

SECRET_KEY = "your-secret-key-here"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

security = HTTPBearer()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
IMAGES_DIR = UPLOAD_DIR / "images"
IMAGES_DIR.mkdir(exist_ok=True)

users_db = {
    "admin": {
        "password": "pass",
        "user": User(name="Admin User", id=1)
    },
    "user": {
        "password": "password123",
        "user": User(name="Regular User", id=2)
    }
}

movietop_list = [
    Movietop(name="Побег из Шоушенка", id=1, cost=25000000, director="Фрэнк Дарабонт"),
    Movietop(name="Крестный отец", id=2, cost=6000000, director="Фрэнсис Форд Коппола"),
    Movietop(name="Темный рыцарь", id=3, cost=185000000, director="Кристофер Нолан"),
    Movietop(name="Крестный отец 2", id=4, cost=13000000, director="Фрэнсис Форд Коппола"),
    Movietop(name="12 разгневанных мужчин", id=5, cost=350000, director="Сидни Люмет"),
    Movietop(name="Список Шиндлера", id=6, cost=22000000, director="Стивен Спилберг"),
    Movietop(name="Властелин колец: Возвращение короля", id=7, cost=94000000, director="Питер Джексон"),
    Movietop(name="Криминальное чтиво", id=8, cost=8000000, director="Квентин Тарантино"),
    Movietop(name="Властелин колец: Братство кольца", id=9, cost=93000000, director="Питер Джексон"),
    Movietop(name="Хороший, плохой, злой", id=10, cost=1200000, director="Серджио Леоне")
]

extended_movies = []

sessions = {}


def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def get_current_user_jwt(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = verify_token(token)
    username = payload.get("sub")
    if username is None or username not in users_db:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    return users_db[username]["user"]


def get_current_user_cookie(request: Request):
    session_token = request.cookies.get("session_token")
    if not session_token or session_token not in sessions:
        return None

    session = sessions[session_token]

    if datetime.utcnow() > session["expires"]:
        del sessions[session_token]
        return None

    session["expires"] = datetime.utcnow() + timedelta(minutes=2)
    return users_db[session["username"]]["user"]


@app.post("/login")
async def login_json(login_data: LoginRequest, response: Response = None):
    if login_data.username in users_db and users_db[login_data.username]["password"] == login_data.password:
        session_token = str(uuid.uuid4())
        expires_at = datetime.utcnow() + timedelta(minutes=2)

        sessions[session_token] = {
            "username": login_data.username,
            "user_id": users_db[login_data.username]["user"].id,
            "login_time": datetime.utcnow(),
            "expires": expires_at
        }

        response.set_cookie(
            key="session_token",
            value=session_token,
            httponly=True,
            secure=False,
            max_age=120
        )
        return {"message": "Login successful"}
    else:
        raise HTTPException(status_code=401, detail="Invalid credentials")


@app.get("/login-form", response_class=HTMLResponse)
async def login_form():
    html = """
    <html>
    <body>
        <h2>Cookie Login Form</h2>
        <form action="/login-cookie" method="post">
            <div>
                <label>Username:</label>
                <input type="text" name="username" value="admin" required>
            </div>
            <div>
                <label>Password:</label>
                <input type="password" name="password" value="pass" required>
            </div>
            <button type="submit">Login with Cookie</button>
        </form>
        <p><a href="/user">Check user info after login</a></p>
        <hr>
        <h2>JWT Login</h2>
        <button onclick="jwtLogin()">Login with JWT</button>
        <div id="jwt-result"></div>
        <script>
            async function jwtLogin() {
                const response = await fetch('/login-jwt', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({username: 'admin', password: 'pass'})
                });
                const data = await response.json();
                localStorage.setItem('jwt_token', data.access_token);
                document.getElementById('jwt-result').innerHTML = 'JWT Token saved! <button onclick="testJWT()">Test JWT Protected Route</button>';
            }
            async function testJWT() {
                const token = localStorage.getItem('jwt_token');
                window.open('/add_film?token=' + token, '_blank');
            }
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)


@app.post("/login-cookie")
async def login_cookie(
        username: str = Form(...),
        password: str = Form(...),
        response: Response = None
):
    if username in users_db and users_db[username]["password"] == password:
        session_token = str(uuid.uuid4())
        expires_at = datetime.utcnow() + timedelta(minutes=2)

        sessions[session_token] = {
            "username": username,
            "user_id": users_db[username]["user"].id,
            "login_time": datetime.utcnow(),
            "expires": expires_at
        }

        response.set_cookie(
            key="session_token",
            value=session_token,
            httponly=True,
            secure=False,
            max_age=120
        )
        return {"message": "Login successful"}
    else:
        raise HTTPException(status_code=401, detail="Invalid credentials")


@app.get("/user")
async def get_user_info(request: Request):
    user = get_current_user_cookie(request)
    if not user:
        return {"message": "Unauthorized"}

    session_token = request.cookies.get("session_token")
    session = sessions[session_token]

    all_movies = [movie.dict() for movie in movietop_list] + extended_movies

    return {
        "user": user.dict(),
        "login_time": session["login_time"].isoformat(),
        "current_time": datetime.utcnow().isoformat(),
        "session_expires": session["expires"].isoformat(),
        "movies": all_movies
    }


@app.post("/login-jwt")
async def login_jwt(login_data: LoginRequest):
    username = login_data.username
    password = login_data.password

    if username in users_db and users_db[username]["password"] == password:
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": username}, expires_delta=access_token_expires
        )
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }
    else:
        raise HTTPException(status_code=401, detail="Invalid credentials")


@app.get("/add_film", response_class=HTMLResponse)
async def add_film_form_jwt(
    request: Request,
    current_user: User = Depends(get_current_user_jwt)
):
    user_info = f'<div>Вы вошли как: {current_user.name}</div>'

    form_html = f"""
    <html>
    <body>
        {user_info}
        <h1>Добавить новый фильм (JWT Protected)</h1>
        <form action="/add-movie" method="post" enctype="multipart/form-data">
            <div>
                <label>Название фильма:</label>
                <input type="text" name="name" required>
            </div>
            <div>
                <label>Режиссер:</label>
                <input type="text" name="director" required>
            </div>
            <div>
                <label>Год выпуска:</label>
                <input type="number" name="year" required>
            </div>
            <div>
                <label>Жанр:</label>
                <input type="text" name="genre" required>
            </div>
            <div>
                <label>Оскар:</label>
                <select name="is_oscar_winner">
                    <option value="true">Да</option>
                    <option value="false">Нет</option>
                </select>
            </div>
            <div>
                <label>Описание:</label>
                <textarea name="description" rows="4"></textarea>
            </div>
            <div>
                <label>Обложка фильма:</label>
                <input type="file" name="image" accept="image/*">
            </div>
            <button type="submit">Добавить фильм</button>
        </form>
    </body>
    </html>
    """
    return HTMLResponse(content=form_html)


@app.get("/")
async def root():
    return {"message": "Добро пожаловать в Movie API!"}


@app.get("/study", response_class=HTMLResponse)
async def get_study_info_html():
    study_html = """
    <html>
    <body>
        <h1>Брянский Государственный Инженерно-Технологический Университет</h1>
        <p>Местоположение: Брянск, Россия</p>
        <p>Специализация: Программная инженерия</p>
        <img src="https://avatars.mds.yandex.net/get-altay/226077/2a000001624c61a61a164a00d5e128a9dd2e/orig" width="300">
    </body>
    </html>
    """
    return HTMLResponse(content=study_html)


@app.get("/movietop/{movie_id}")
async def get_movie_by_id(movie_id: int):
    for movie in movietop_list:
        if movie.id == movie_id:
            return movie.dict()
    raise HTTPException(status_code=404, detail="Фильм не найден")


@app.post("/add-movie")
async def add_movie(
        name: str = Form(...),
        director: str = Form(...),
        year: int = Form(...),
        genre: str = Form(...),
        is_oscar_winner: bool = Form(...),
        description: str = Form(None),
        image: UploadFile = File(None)
):
    new_id = max([movie.id for movie in movietop_list], default=0) + len(extended_movies) + 1

    image_path = None
    if image:
        image_extension = image.filename.split('.')[-1]
        image_path = IMAGES_DIR / f"movie_{new_id}.{image_extension}"
        with open(image_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)

    movie_data = {
        "id": new_id,
        "name": name,
        "director": director,
        "year": year,
        "genre": genre,
        "is_oscar_winner": is_oscar_winner,
        "description": description,
        "image_file": str(image_path) if image_path else None
    }

    extended_movies.append(movie_data)
    return {"message": "Фильм добавлен", "movie": movie_data}


@app.get("/movies")
async def get_all_movies():
    return extended_movies


@app.get("/movie/{movie_id}/full")
async def get_movie_full(movie_id: int):
    movie = next((m for m in extended_movies if m["id"] == movie_id), None)
    if movie:
        return movie

    movie = next((m for m in movietop_list if m.id == movie_id), None)
    if movie:
        return {
            "id": movie.id,
            "name": movie.name,
            "director": movie.director,
            "cost": movie.cost,
            "year": None,
            "genre": None,
            "image_file": None
        }

    return {"error": "Фильм не найден", "movie_id": movie_id}


@app.get("/movie/{movie_id}/image")
async def get_movie_image(movie_id: int):
    movie = next((m for m in extended_movies if m["id"] == movie_id), None)
    if movie and movie.get("image_file") and Path(movie["image_file"]).exists():
        return FileResponse(movie["image_file"])

    default_image = IMAGES_DIR / "default.jpg"
    if not default_image.exists():
        from PIL import Image, ImageDraw
        img = Image.new('RGB', (300, 400), color='lightgray')
        ImageDraw.Draw(img).text((50, 180), "No Image", fill='black')
        img.save(default_image)

    return FileResponse(default_image)


@app.get("/movie/{movie_id}/view", response_class=HTMLResponse)
async def view_movie_with_image(movie_id: int):
    movie = next((m for m in extended_movies if m["id"] == movie_id), None)

    if not movie:
        movie_obj = next((m for m in movietop_list if m.id == movie_id), None)
        if movie_obj:
            movie = {
                "id": movie_obj.id,
                "name": movie_obj.name,
                "director": movie_obj.director,
                "cost": movie_obj.cost,
                "year": "Не указан",
                "genre": "Не указан"
            }

    if not movie:
        raise HTTPException(status_code=404, detail="Фильм не найден")

    html_content = f"""
    <html>
    <body>
        <h1>{movie['name']}</h1>
        <img src="/movie/{movie_id}/image" width="300">
        <p>Режиссер: {movie['director']}</p>
        <p>Год: {movie.get('year', 'Не указан')}</p>
        <p>Жанр: {movie.get('genre', 'Не указан')}</p>
        <p>Бюджет: {movie.get('cost', 'Не указан')}</p>
        <a href="/add-movie-form">Добавить фильм</a>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.get("/add-movie-form", response_class=HTMLResponse)
async def add_movie_form():
    html = """
    <html>
    <body>
        <h1>Добавить новый фильм (Open)</h1>
        <form action="/add-movie" method="post" enctype="multipart/form-data">
            <div>
                <label>Название фильма:</label>
                <input type="text" name="name" required>
            </div>
            <div>
                <label>Режиссер:</label>
                <input type="text" name="director" required>
            </div>
            <div>
                <label>Год выпуска:</label>
                <input type="number" name="year" required>
            </div>
            <div>
                <label>Жанр:</label>
                <input type="text" name="genre" required>
            </div>
            <div>
                <label>Оскар:</label>
                <select name="is_oscar_winner">
                    <option value="true">Да</option>
                    <option value="false">Нет</option>
                </select>
            </div>
            <div>
                <label>Описание:</label>
                <textarea name="description" rows="4"></textarea>
            </div>
            <div>
                <label>Обложка фильма:</label>
                <input type="file" name="image" accept="image/*">
            </div>
            <button type="submit">Добавить фильм</button>
        </form>
    </body>
    </html>
    """
    return HTMLResponse(content=html)


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8165,
        reload=True
    )