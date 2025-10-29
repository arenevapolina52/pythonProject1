from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request, Response, Depends
from fastapi.responses import HTMLResponse, FileResponse
import uvicorn
import shutil
from pathlib import Path
from datetime import datetime

from models import UserLogin, MovieCreate
from security import create_access_token, verify_password, get_current_user
from db import users_db, movietop_list, extended_movies, get_user_by_username
from dependencies import get_current_active_user
from rbac import check_permission

app = FastAPI(title="Movie API", description="API для информации о фильмах")

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
IMAGES_DIR = UPLOAD_DIR / "images"
IMAGES_DIR.mkdir(exist_ok=True)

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

@app.get("/login", response_class=HTMLResponse)
async def login_form():
    login_html = """
    <html>
    <body>
        <h1>Вход в систему</h1>
        <form id="loginForm">
            <div>
                <label>Имя пользователя:</label>
                <input type="text" name="username" required>
            </div>
            <div>
                <label>Пароль:</label>
                <input type="password" name="password" required>
            </div>
            <button type="submit">Войти</button>
        </form>
        <div id="message"></div>
        
        <script>
            document.getElementById('loginForm').addEventListener('submit', async function(e) {
                e.preventDefault();
                const formData = new FormData(this);
                
                try {
                    const response = await fetch('/login', {
                        method: 'POST',
                        body: formData
                    });
                    
                    const data = await response.json();
                    
                    if (response.ok) {
                        document.getElementById('message').innerHTML = 'Успешный вход!';
                        localStorage.setItem('access_token', data.access_token);
                        setTimeout(() => {
                            window.location.href = '/user';
                        }, 1000);
                    } else {
                        document.getElementById('message').innerHTML = 'Ошибка: ' + data.detail;
                    }
                } catch (error) {
                    document.getElementById('message').innerHTML = 'Ошибка соединения';
                }
            });
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=login_html)

@app.post("/login")
async def login(response: Response, username: str = Form(...), password: str = Form(...)):
    user = get_user_by_username(username)
    if not user or not verify_password(password, user["password"]):
        raise HTTPException(status_code=401, detail="Неверное имя пользователя или пароль")
    
    access_token = create_access_token(data={"sub": username, "role": user["role"]})
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=7200
    )
    
    return {
        "message": "Вход выполнен успешно", 
        "access_token": access_token,
        "token_type": "bearer"
    }

@app.post("/logout")
async def logout(response: Response, current_user: dict = Depends(get_current_active_user)):
    response.delete_cookie("access_token")
    return {"message": "Выход выполнен успешно"}

@app.get("/user")
async def get_user_profile(current_user: dict = Depends(get_current_active_user)):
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
        "movies": all_movies,
        "movies_count": len(all_movies),
        "timestamp": datetime.now().isoformat()
    }

@app.get("/movietop/{movie_id}")
async def get_movie_by_id(movie_id: int, current_user: dict = Depends(get_current_active_user)):
    for movie in movietop_list:
        if movie.id == movie_id:
            return movie.dict()
    raise HTTPException(status_code=404, detail="Фильм не найден")

@app.get("/add-movie-form", response_class=HTMLResponse)
@check_permission("create")
async def add_movie_form(current_user: dict = Depends(get_current_active_user)):
    form_html = f"""
    <html>
    <body>
        <div>
            Вы вошли как: {current_user['username']} (Роль: {current_user['role']})
        </div>
        <div>
            <a href="/user">Профиль</a>
            <a href="/movies">Все фильмы</a>
            <a href="/logout">Выйти</a>
        </div>
        <h1>Добавить новый фильм</h1>
        <form action="/add-movie" method="post" enctype="multipart/form-data" id="movieForm">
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
                <input type="number" name="year" min="1900" max="2030" required>
            </div>
            <div>
                <label>Жанр:</label>
                <input type="text" name="genre" required>
            </div>
            <div>
                <label>Обложка фильма:</label>
                <input type="file" name="image" accept="image/*">
            </div>
            <button type="submit">Добавить фильм</button>
        </form>
        <div id="message"></div>
        
        <script>
            document.getElementById('movieForm').addEventListener('submit', async function(e) {{
                e.preventDefault();
                const formData = new FormData(this);
                const token = localStorage.getItem('access_token');
                
                try {{
                    const response = await fetch('/add-movie', {{
                        method: 'POST',
                        body: formData,
                        headers: {{
                            'Authorization': `Bearer ${{token}}`
                        }}
                    }});
                    
                    const data = await response.json();
                    
                    if (response.ok) {{
                        document.getElementById('message').innerHTML = 'Фильм добавлен!';
                        this.reset();
                    }} else {{
                        document.getElementById('message').innerHTML = 'Ошибка: ' + data.detail;
                    }}
                }} catch (error) {{
                    document.getElementById('message').innerHTML = 'Ошибка соединения';
                }}
            }});
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=form_html)

@app.post("/add-movie")
@check_permission("create")
async def add_movie(
    name: str = Form(...),
    director: str = Form(...),
    year: int = Form(...),
    genre: str = Form(...),
    image: UploadFile = File(None),
    current_user: dict = Depends(get_current_active_user)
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
        "image_file": str(image_path) if image_path else None,
        "created_by": current_user["username"]
    }

    extended_movies.append(movie_data)
    return {"message": "Фильм добавлен", "movie": movie_data}

@app.get("/movies")
async def get_all_movies(current_user: dict = Depends(get_current_active_user)):
    return extended_movies

@app.get("/movie/{movie_id}/full")
async def get_movie_full(movie_id: int, current_user: dict = Depends(get_current_active_user)):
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
async def view_movie_with_image(movie_id: int, current_user: dict = Depends(get_current_active_user)):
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

    created_by = f'<p>Добавлен пользователем: {movie.get("created_by", "Неизвестно")}</p>' if movie.get('created_by') else ''

    html_content = f"""
    <html>
    <body>
        <div>
            Вы вошли как: {current_user['username']} (Роль: {current_user['role']})
        </div>
        <div>
            <a href="/user">Профиль</a>
            <a href="/movies">Все фильмы</a>
            <a href="/add-movie-form">Добавить фильм</a>
            <a href="/logout">Выйти</a>
        </div>
        <h1>{movie['name']}</h1>
        <img src="/movie/{movie_id}/image" width="300">
        <p>Режиссер: {movie['director']}</p>
        <p>Год: {movie.get('year', 'Не указан')}</p>
        <p>Жанр: {movie.get('genre', 'Не указан')}</p>
        <p>Бюджет: {movie.get('cost', 'Не указан')}</p>
        {created_by}
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.get("/admin")
@check_permission("admin")
async def admin_panel(current_user: dict = Depends(get_current_active_user)):
    return {
        "message": "Добро пожаловать в админ-панель!",
        "users_count": len(users_db),
        "movies_count": len(movietop_list) + len(extended_movies),
        "current_user": current_user
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8165,
        reload=True
    )