from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, FileResponse
from models import Movietop, MovieCreate
import uvicorn
import os
import shutil
from typing import List
from pathlib import Path

app = FastAPI(title="Movie API", description="API для информации о фильмах")

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
IMAGES_DIR = UPLOAD_DIR / "images"
IMAGES_DIR.mkdir(exist_ok=True)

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


@app.get("/movietop/{movie_id}")
async def get_movie_by_id(movie_id: int):
    for movie in movietop_list:
        if movie.id == movie_id:
            return movie.dict()
    raise HTTPException(status_code=404, detail="Фильм не найден")


@app.get("/add-movie-form", response_class=HTMLResponse)
async def add_movie_form():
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
        </style>
    </head>
    <body>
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
        <p><b>Режиссер:</b> {movie['director']}</p>
        <p><b>Год:</b> {movie.get('year', 'Не указан')}</p>
        <p><b>Жанр:</b> {movie.get('genre', 'Не указан')}</p>
        <p><b>Бюджет:</b> {movie.get('cost', 'Не указан')}</p>
        <a href="/add-movie-form">Добавить фильм</a>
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