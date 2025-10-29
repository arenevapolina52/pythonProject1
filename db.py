from security import get_password_hash
from models import Movietop

users_db = {
    "admin": {
        "username": "admin",
        "password": get_password_hash("admin123"),
        "id": 1,
        "role": "admin"
    },
    "user": {
        "username": "user", 
        "password": get_password_hash("user123"),
        "id": 2,
        "role": "user"
    },
    "moderator": {
        "username": "moderator",
        "password": get_password_hash("mod123"),
        "id": 3,
        "role": "moderator"
    }
}

def get_user_by_username(username: str):
    return users_db.get(username)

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