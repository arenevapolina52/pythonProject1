from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import uvicorn
from models import Movietop

app = FastAPI()

movies_data = [
    Movietop(id=1, name="Побег из Шоушенка", cost=25000000, director="Фрэнк Дарабонт"),
    Movietop(id=2, name="Крестный отец", cost=6000000, director="Фрэнсис Форд Коппола"),
    Movietop(id=3, name="Темный рыцарь", cost=185000000, director="Кристофер Нолан"),
    Movietop(id=4, name="Криминальное чтиво", cost=8000000, director="Квентин Тарантино"),
    Movietop(id=5, name="Форрест Гамп", cost=55000000, director="Роберт Земекис"),
    Movietop(id=6, name="Начало", cost=160000000, director="Кристофер Нолан"),
    Movietop(id=7, name="Матрица", cost=63000000, director="Братья Вачовски"),
    Movietop(id=8, name="Список Шиндлера", cost=22000000, director="Стивен Спилберг"),
    Movietop(id=9, name="Властелин колец: Братство кольца", cost=93000000, director="Питер Джексон"),
    Movietop(id=10, name="Зеленая миля", cost=60000000, director="Фрэнк Дарабонт")
]


@app.get("/")
async def root():
    return {"message": "Service is running on port 8165"}


@app.get("/study", response_class=HTMLResponse)
async def study_info():
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>БГИТУ</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .container { max-width: 800px; margin: 0 auto; }
            .photo { max-width: 500px; margin: 20px 0; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Брянский государственный инженерно-технологический университет</h1>

            <img src="https://avatars.mds.yandex.net/i?id=6334d920d5a5d0abbdcfff8434728ad5-5391086-images-thumbs&n=13 text=БГИТУ" 
                 alt="БГИТУ" class="photo">

            <h2>Информация:</h2>
            <ul>
                <li><strong>Местоположение:</strong> Брянск, Россия</li>
                <li><strong>Основан:</strong> 1930 год</li>
                <li><strong>Факультет:</strong> Информационные технологии</li>
                <li><strong>Специальность:</strong> Программная инженерия</li>
                <li><strong>Курс:</strong> 2 курс</li>
            </ul>
        </div>
    </body>
    </html>
    """
    return html_content


@app.get("/study/json")
async def study_info_json():
    return {
        "university": "Брянский государственный инженерно-технологический университет",
        "location": "Брянск, Россия",
        "foundation_year": 1930,
        "faculty": "Информационные технологии",
        "program": "Программная инженерия",
        "year": "2 курс"
    }


@app.get("/movietop")
async def get_movietop():
    return movies_data


@app.get("/movietop/html", response_class=HTMLResponse)
async def get_movietop_html():
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Топ-10 фильмов</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .container { max-width: 1000px; margin: 0 auto; }
            table { width: 100%; border-collapse: collapse; margin-top: 20px; }
            th, td { border: 1px solid #ddd; padding: 12px; text-align: left; }
            th { background-color: #f2f2f2; }
            tr:nth-child(even) { background-color: #f9f9f9; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1> Топ-10 фильмов</h1>
            <table>
                <tr>
                    <th>ID</th>
                    <th>Название</th>
                    <th>Бюджет ($)</th>
                    <th>Режиссер</th>
                </tr>
    """

    for movie in movies_data:
        html_content += f"""
                <tr>
                    <td>{movie.id}</td>
                    <td><strong>{movie.name}</strong></td>
                    <td>{movie.cost:,}</td>
                    <td>{movie.director}</td>
                </tr>
        """

    html_content += """
            </table>
        </div>
    </body>
    </html>
    """
    return html_content


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8165, reload=True)