from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request, Response, Depends
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.security import HTTPBearer
import uvicorn
import os
import shutil
from typing import List, Optional, Dict, Any
from pathlib import Path
import uuid
from datetime import datetime, timedelta
import secrets

app = FastAPI(title="Movie API", description="API для информации о фильмах")

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
IMAGES_DIR = UPLOAD_DIR / "images"
IMAGES_DIR.mkdir(exist_ok=True)

sessions: Dict[str, Dict[str, Any]] = {}

users_db = {
    "admin": {"password": "admin123", "id": 1, "name": "Администратор"},
    "user": {"password": "user123", "id": 2, "name": "Пользователь"}
}

class Movietop:
    def __init__(self, name: str, id: int, cost: int, director: str):
        self.name = name
        self.id = id
        self.cost = cost
        self.director = str

    def dict(self):
        return {
            "name": self.name,
            "id": self.id,
            "cost": self.cost,
            "director": self.director
        }

class MovieCreate:
    def __init__(self, name: str, director: str, year: int, genre: str):
        self.name = name
        self.director = director
        self.year = year
        self.genre = genre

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

def create_session(user_data: dict) -> str:
    """Создание новой сессии"""
    session_token = str(uuid.uuid4())
    now = datetime.now()
    expires_at = now + timedelta(minutes=2)  
    
    sessions[session_token] = {
        "user_data": user_data,
        "created_at": now,
        "expires_at": expires_at,
        "last_accessed": now
    }
    
    return session_token

def validate_session(session_token: str) -> Optional[dict]:
    """Проверка валидности сессии"""
    if session_token not in sessions:
        return None
    
    session = sessions[session_token]
    now = datetime.now()
    
    if now > session["expires_at"]:
        del sessions[session_token]
        return None
    
    session["last_accessed"] = now
    session["expires_at"] = now + timedelta(minutes=2)
    
    return session

def cleanup_expired_sessions():
    """Очистка просроченных сессий"""
    now = datetime.now()
    expired_tokens = [
        token for token, session in sessions.items() 
        if now > session["expires_at"]
    ]
    
    for token in expired_tokens:
        del sessions[token]

async def get_current_user(request: Request):
    """Получение текущего пользователя из сессии"""
    session_token = request.cookies.get("session_token")
    
    if not session_token:
        raise HTTPException(status_code=401, detail="Не авторизован")
    
    session = validate_session(session_token)
    if not session:
        raise HTTPException(status_code=401, detail="Сессия истекла")
    
    return session["user_data"]

@app.get("/")
async def root():
    return {"message": "Добро пожаловать в Movie API!"}

@app.get("/study", response_class=HTMLResponse)
async def get_study_info_html():
    study_html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Учебное заведение</title>
        <style>
            body { font-family: Arial; margin: 40px; }
            .card { background: #fff; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            img { max-width: 300px; border-radius: 8px; margin: 15px 0; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>Брянский Государственный Инженерно-Технологический Университет</h1>
            <p><strong> Местоположение:</strong> Брянск, Россия</p>
            <p><strong> Специализация:</strong> Программная инженерия</p>
            <img src="https://avatars.mds.yandex.net/get-altay/226077/2a000001624c61a61a164a00d5e128a9dd2e/orig" alt="ИТМО">
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=study_html)

@app.get("/login", response_class=HTMLResponse)
async def login_form():
    """Форма входа"""
    login_html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Вход в систему</title>
        <style>
            body { font-family: Arial; margin: 40px; background: #f5f5f5; }
            .login-container { 
                background: #fff; 
                padding: 30px; 
                border-radius: 10px; 
                box-shadow: 0 2px 10px rgba(0,0,0,0.1); 
                max-width: 400px; 
                margin: 0 auto;
            }
            .form-group { margin-bottom: 20px; }
            label { display: block; margin-bottom: 5px; font-weight: bold; }
            input { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 4px; box-sizing: border-box; }
            button { 
                background: #007bff; 
                color: white; 
                padding: 12px 20px; 
                border: none; 
                border-radius: 4px; 
                cursor: pointer; 
                width: 100%;
                font-size: 16px;
            }
            button:hover { background: #0056b3; }
            .error { color: red; margin-top: 10px; }
            .success { color: green; margin-top: 10px; }
            h1 { text-align: center; margin-bottom: 30px; }
        </style>
    </head>
    <body>
        <div class="login-container">
            <h1>Вход в систему</h1>
            <form id="loginForm">
                <div class="form-group">
                    <label for="username">Имя пользователя:</label>
                    <input type="text" id="username" name="username" required>
                </div>

                <div class="form-group">
                    <label for="password">Пароль:</label>
                    <input type="password" id="password" name="password" required>
                </div>

                <button type="submit">Войти</button>
            </form>
            <div id="message"></div>
            
            <script>
                document.getElementById('loginForm').addEventListener('submit', async function(e) {
                    e.preventDefault();
                    
                    const formData = new FormData();
                    formData.append('username', document.getElementById('username').value);
                    formData.append('password', document.getElementById('password').value);
                    
                    try {
                        const response = await fetch('/login', {
                            method: 'POST',
                            body: formData
                        });
                        
                        const data = await response.json();
                        
                        if (response.ok) {
                            document.getElementById('message').innerHTML = 
                                '<div class="success">' + data.message + '</div>';
                            setTimeout(() => {
                                window.location.href = '/user';
                            }, 1000);
                        } else {
                            document.getElementById('message').innerHTML = 
                                '<div class="error">' + data.detail + '</div>';
                        }
                    } catch (error) {
                        document.getElementById('message').innerHTML = 
                            '<div class="error">Ошибка соединения</div>';
                    }
                });
            </script>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=login_html)

@app.post("/login")
async def login(response: Response, username: str = Form(...), password: str = Form(...)):
    """Эндпоинт для входа в систему"""
    cleanup_expired_sessions()  
    if username not in users_db or users_db[username]["password"] != password:
        raise HTTPException(status_code=401, detail="Неверное имя пользователя или пароль")
    
    user_data = users_db[username]
    session_token = create_session(user_data)
    
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=False, 
        samesite="lax",
        max_age=120  
    )
    
    return {"message": "Вход выполнен успешно", "user": user_data}

@app.post("/logout")
async def logout(response: Response, current_user: dict = Depends(get_current_user)):
    """Выход из системы"""
    session_token = None
    for token, session in sessions.items():
        if session["user_data"]["id"] == current_user["id"]:
            session_token = token
            break
    
    if session_token:
        del sessions[session_token]
    
    response.delete_cookie("session_token")
    return {"message": "Выход выполнен успешно"}

@app.get("/user")
async def get_user_profile(current_user: dict = Depends(get_current_user)):
    """Защищенный маршрут с информацией о пользователе и фильмах"""
    session_token = None
    current_session = None
    
    for token, session in sessions.items():
        if session["user_data"]["id"] == current_user["id"]:
            session_token = token
            current_session = session
            break
    
    if not current_session:
        raise HTTPException(status_code=401, detail="Сессия не найдена")
    
    session_info = {
        "created_at": current_session["created_at"].isoformat(),
        "last_accessed": current_session["last_accessed"].isoformat(),
        "expires_at": current_session["expires_at"].isoformat(),
        "time_remaining_seconds": int((current_session["expires_at"] - datetime.now()).total_seconds())
    }
    
    all_movies = []
    
    for movie in movietop_list:
        all_movies.append({
            "id": movie.id,
            "name": movie.name,
            "director": movie.director,
            "cost": movie.cost,
            "type": "top_movie"
        })
    for movie in extended_movies:
        all_movies.append({
            "id": movie["id"],
            "name": movie["name"],
            "director": movie["director"],
            "year": movie.get("year"),
            "genre": movie.get("genre"),
            "image_file": movie.get("image_file"),
            "type": "extended_movie"
        })
    
    return {
        "user_profile": current_user,
        "session_info": session_info,
        "movies": all_movies,
        "movies_count": len(all_movies)
    }

@app.get("/movietop/{movie_id}")
async def get_movie_by_id(movie_id: int):
    for movie in movietop_list:
        if movie.id == movie_id:
            return movie.dict()
    raise HTTPException(status_code=404, detail="Фильм не найден")

@app.get("/add-movie-form", response_class=HTMLResponse)
async def add_movie_form(current_user: dict = Depends(get_current_user)):
    form_html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Добавить фильм</title>
        <style>
            body { font-family: Arial; margin: 40px; }
            .form-container { background: #fff; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); max-width: 500px; }
            .form-group { margin-bottom: 20px; }
            label { display: block; margin-bottom: 5px; font-weight: bold; }
            input, textarea, select { width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px; }
            button { background: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
            button:hover { background: #0056b3; }
            .nav { margin-bottom: 20px; }
            .nav a { margin-right: 15px; text-decoration: none; color: #007bff; }
        </style>
    </head>
    <body>
        <div class="nav">
            <a href="/user">Профиль</a>
            <a href="/movies">Все фильмы</a>
            <a href="/logout">Выйти</a>
        </div>
        <div class="form-container">
            <h1>Добавить новый фильм</h1>
            <form action="/add-movie" method="post" enctype="multipart/form-data">
                <div class="form-group">
                    <label for="name">Название фильма:</label>
                    <input type="text" id="name" name="name" required>
                </div>

                <div class="form-group">
                    <label for="director">Режиссер:</label>
                    <input type="text" id="director" name="director" required>
                </div>

                <div class="form-group">
                    <label for="year">Год выпуска:</label>
                    <input type="number" id="year" name="year" min="1900" max="2030" required>
                </div>

                <div class="form-group">
                    <label for="genre">Жанр:</label>
                    <input type="text" id="genre" name="genre" required>
                </div>

                <div class="form-group">
                    <label for="image">Обложка фильма:</label>
                    <input type="file" id="image" name="image" accept="image/*">
                </div>

                <button type="submit">Добавить фильм</button>
            </form>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=form_html)

@app.post("/add-movie")
async def add_movie(
    name: str = Form(...),
    director: str = Form(...),
    year: int = Form(...),
    genre: str = Form(...),
    image: UploadFile = File(None),
    current_user: dict = Depends(get_current_user)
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
        "image_file": str(image_path) if image_path else None
    }

    extended_movies.append(movie_data)
    return {"message": "Фильм добавлен", "movie": movie_data}

@app.get("/movies")
async def get_all_movies(current_user: dict = Depends(get_current_user)):
    return extended_movies

@app.get("/movie/{movie_id}/full")
async def get_movie_full(movie_id: int, current_user: dict = Depends(get_current_user)):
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
async def view_movie_with_image(movie_id: int, current_user: dict = Depends(get_current_user)):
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
        <div style="margin-bottom: 20px;">
            <a href="/user">Профиль</a> | 
            <a href="/movies">Все фильмы</a> | 
            <a href="/add-movie-form">Добавить фильм</a> | 
            <a href="/logout">Выйти</a>
        </div>
        <h1>{movie['name']}</h1>
        <img src="/movie/{movie_id}/image" width="300">
        <p><b>Режиссер:</b> {movie['director']}</p>
        <p><b>Год:</b> {movie.get('year', 'Не указан')}</p>
        <p><b>Жанр:</b> {movie.get('genre', 'Не указан')}</p>
        <p><b>Бюджет:</b> {movie.get('cost', 'Не указан')}</p>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8165,
        reload=True
    )