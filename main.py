from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Response, Request, Depends
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from models import Movietop, MovieCreate, User, LoginRequest
import uvicorn
import os
import shutil
from typing import List, Dict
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
active_sessions = []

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
        active_sessions[:] = [s for s in active_sessions if s["session_token"] != session_token]
        return None
    session["expires"] = datetime.utcnow() + timedelta(minutes=2)
    return users_db[session["username"]]["user"]

@app.post("/login")
async def login_json(login_data: LoginRequest, response: Response = None):
    if login_data.username in users_db and users_db[login_data.username]["password"] == login_data.password:
        session_token = str(uuid.uuid4())
        expires_at = datetime.utcnow() + timedelta(minutes=2)
        session_data = {
            "session_token": session_token,
            "username": login_data.username,
            "user_id": users_db[login_data.username]["user"].id,
            "login_time": datetime.utcnow(),
            "expires": expires_at
        }
        sessions[session_token] = session_data
        active_sessions.append(session_data)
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
    <head>
        <title>Movie API - Login</title>
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }
            body {
                background: linear-gradient(135deg, #0c0c0c 0%, #1a1a1a 100%);
                color: #e0e0e0;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                min-height: 100vh;
                padding: 20px;
            }
            .container {
                max-width: 500px;
                margin: 0 auto;
                background: #1e1e1e;
                border-radius: 10px;
                padding: 30px;
                box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
                border: 1px solid #333;
            }
            h2 {
                color: #ff6b35;
                text-align: center;
                margin-bottom: 30px;
                font-size: 28px;
            }
            .form-group {
                margin-bottom: 20px;
            }
            label {
                display: block;
                margin-bottom: 8px;
                color: #b0b0b0;
                font-weight: 500;
            }
            input[type="text"],
            input[type="password"] {
                width: 100%;
                padding: 12px;
                background: #2d2d2d;
                border: 1px solid #444;
                border-radius: 6px;
                color: #e0e0e0;
                font-size: 16px;
            }
            input[type="text"]:focus,
            input[type="password"]:focus {
                outline: none;
                border-color: #ff6b35;
            }
            button {
                width: 100%;
                padding: 12px;
                background: #ff6b35;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 16px;
                font-weight: 600;
                cursor: pointer;
                margin: 10px 0;
            }
            button:hover {
                background: #e55a2b;
            }
            .divider {
                height: 1px;
                background: #444;
                margin: 30px 0;
            }
            .jwt-section {
                background: #252525;
                padding: 20px;
                border-radius: 8px;
                margin-top: 20px;
            }
            .jwt-button {
                background: #667eea;
            }
            .jwt-button:hover {
                background: #5a6fd8;
            }
            a {
                color: #ff6b35;
                text-decoration: none;
            }
            a:hover {
                color: #ff8e53;
                text-decoration: underline;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h2>Movie API</h2>
            <div class="form-section">
                <h3>Cookie Login</h3>
                <form action="/login-cookie" method="post">
                    <div class="form-group">
                        <label>Username:</label>
                        <input type="text" name="username" value="admin" required>
                    </div>
                    <div class="form-group">
                        <label>Password:</label>
                        <input type="password" name="password" value="pass" required>
                    </div>
                    <button type="submit">Login with Cookie</button>
                </form>
                <p style="text-align: center; margin-top: 15px;">
                    <a href="/user">Check user info after login</a>
                </p>
            </div>
            <div class="divider"></div>
            <div class="jwt-section">
                <h3>JWT Authentication</h3>
                <button class="jwt-button" onclick="jwtLogin()">Login with JWT</button>
                <div id="jwt-result" style="margin-top: 15px;"></div>
            </div>
        </div>
        <script>
            async function jwtLogin() {
                const response = await fetch('/login-jwt', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({username: 'admin', password: 'pass'})
                });
                if (response.ok) {
                    const data = await response.json();
                    localStorage.setItem('jwt_token', data.access_token);
                    document.getElementById('jwt-result').innerHTML = 
                        '<div style="color: #4CAF50; background: #1a1a1a; padding: 10px; border-radius: 5px;">' +
                        'JWT Token saved! <button onclick="testJWT()" style="margin-left: 10px;">Test Protected Route</button>' +
                        '</div>';
                } else {
                    document.getElementById('jwt-result').innerHTML = 
                        '<div style="color: #f44336; background: #1a1a1a; padding: 10px; border-radius: 5px;">' +
                        'Login failed' +
                        '</div>';
                }
            }
            async function testJWT() {
                const token = localStorage.getItem('jwt_token');
                if (token) {
                    window.open('/add_film?token=' + token, '_blank');
                }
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
        session_data = {
            "session_token": session_token,
            "username": username,
            "user_id": users_db[username]["user"].id,
            "login_time": datetime.utcnow(),
            "expires": expires_at
        }
        sessions[session_token] = session_data
        active_sessions.append(session_data)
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
    current_user = get_current_user_cookie(request)
    if not current_user:
        return {"message": "Unauthorized"}
    session_token = request.cookies.get("session_token")
    current_session = sessions.get(session_token)
    all_movies = [movie.dict() for movie in movietop_list] + extended_movies
    users_html = ""
    for i, session in enumerate(active_sessions, 1):
        user = users_db[session["username"]]["user"]
        time_remaining = (session["expires"] - datetime.utcnow()).total_seconds()
        minutes_remaining = max(0, int(time_remaining // 60))
        seconds_remaining = max(0, int(time_remaining % 60))
        users_html += f'''
        <div class="user-card {'current-user' if session['session_token'] == session_token else ''}">
            <div class="user-header">
                <span class="user-number">#{i}</span>
                <span class="user-name">{user.name}</span>
                {'<span class="current-badge">(You)</span>' if session['session_token'] == session_token else ''}
            </div>
            <div class="user-info">
                <p><strong>Username:</strong> {session['username']}</p>
                <p><strong>User ID:</strong> {user.id}</p>
                <p><strong>Login Time:</strong> {session['login_time'].strftime('%Y-%m-%d %H:%M:%S')}</p>
                <p><strong>Session Expires:</strong> {session['expires'].strftime('%Y-%m-%d %H:%M:%S')}</p>
                <p><strong>Time Remaining:</strong> {minutes_remaining}m {seconds_remaining}s</p>
                <p><strong>Session Token:</strong> <code>{session['session_token'][:8]}...</code></p>
            </div>
        </div>
        '''
    movies_html = ""
    for movie in all_movies:
        movie_name = movie.get("name", "Unknown")
        movie_director = movie.get("director", "Unknown")
        movie_cost = movie.get("cost", "N/A")
        movie_year = movie.get("year", "N/A")
        movie_genre = movie.get("genre", "N/A")
        movies_html += f'''
        <div class="movie-card">
            <div class="movie-title">{movie_name}</div>
            <div class="movie-info"><strong>Director:</strong> {movie_director}</div>
            <div class="movie-info"><strong>Cost:</strong> ${movie_cost:,}</div>
            <div class="movie-info"><strong>Year:</strong> {movie_year}</div>
            <div class="movie-info"><strong>Genre:</strong> {movie_genre}</div>
        </div>
        '''
    html = f"""
    <html>
    <head>
        <title>User Sessions</title>
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            body {{
                background: linear-gradient(135deg, #0c0c0c 0%, #1a1a1a 100%);
                color: #e0e0e0;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                min-height: 100vh;
                padding: 20px;
            }}
            .container {{
                max-width: 1200px;
                margin: 0 auto;
            }}
            .header {{
                background: #1e1e1e;
                padding: 30px;
                border-radius: 10px;
                margin-bottom: 30px;
                box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
                border: 1px solid #333;
            }}
            h1 {{
                color: #ff6b35;
                margin-bottom: 20px;
            }}
            .stats {{
                background: #252525;
                padding: 20px;
                border-radius: 8px;
                margin-bottom: 20px;
                border-left: 4px solid #ff6b35;
            }}
            .users-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
                gap: 20px;
                margin-bottom: 30px;
            }}
            .user-card {{
                background: #1e1e1e;
                border-radius: 8px;
                padding: 20px;
                border: 1px solid #333;
            }}
            .user-card.current-user {{
                border-color: #ff6b35;
                box-shadow: 0 0 10px rgba(255, 107, 53, 0.3);
            }}
            .user-header {{
                display: flex;
                align-items: center;
                margin-bottom: 15px;
                padding-bottom: 10px;
                border-bottom: 1px solid #333;
            }}
            .user-number {{
                background: #ff6b35;
                color: white;
                padding: 5px 10px;
                border-radius: 20px;
                font-weight: bold;
                margin-right: 10px;
            }}
            .user-name {{
                color: #ff6b35;
                font-weight: bold;
                font-size: 18px;
            }}
            .current-badge {{
                background: #4CAF50;
                color: white;
                padding: 2px 8px;
                border-radius: 10px;
                font-size: 12px;
                margin-left: 10px;
            }}
            .user-info p {{
                margin-bottom: 8px;
                color: #b0b0b0;
            }}
            .user-info code {{
                background: #2d2d2d;
                padding: 2px 6px;
                border-radius: 4px;
                font-family: monospace;
            }}
            .movies-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
                gap: 20px;
                margin-top: 30px;
            }}
            .movie-card {{
                background: #1e1e1e;
                border-radius: 8px;
                padding: 20px;
                border: 1px solid #333;
            }}
            .movie-card:hover {{
                border-color: #ff6b35;
            }}
            .movie-title {{
                color: #ff6b35;
                font-size: 18px;
                font-weight: bold;
                margin-bottom: 10px;
            }}
            .movie-info {{
                color: #b0b0b0;
                margin-bottom: 5px;
            }}
            .back-link {{
                display: inline-block;
                margin-top: 20px;
                color: #ff6b35;
                text-decoration: none;
                padding: 10px 20px;
                border: 1px solid #ff6b35;
                border-radius: 5px;
            }}
            .back-link:hover {{
                background: #ff6b35;
                color: white;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Active User Sessions</h1>
                <div class="stats">
                    <p><strong>Total Active Sessions:</strong> {len(active_sessions)}</p>
                    <p><strong>Current User:</strong> {current_user.name} (ID: {current_user.id})</p>
                    <p><strong>Current Time:</strong> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}</p>
                </div>
            </div>
            <h2 style="color: #ff6b35; margin-bottom: 20px;">Active Users ({len(active_sessions)})</h2>
            <div class="users-grid">
                {users_html}
            </div>
            <h2 style="color: #ff6b35; margin-bottom: 20px;">Movies Collection ({len(all_movies)})</h2>
            <div class="movies-grid">
                {movies_html}
            </div>
            <a href="/login-form" class="back-link">Back to Login</a>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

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
    user_info = f'''
    <div class="user-info">
        <strong>Logged in as:</strong> {current_user.name}
    </div>
    '''
    form_html = f"""
    <html>
    <head>
        <title>Add New Film</title>
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            body {{
                background: linear-gradient(135deg, #0c0c0c 0%, #1a1a1a 100%);
                color: #e0e0e0;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                min-height: 100vh;
                padding: 20px;
            }}
            .container {{
                max-width: 600px;
                margin: 0 auto;
                background: #1e1e1e;
                border-radius: 10px;
                padding: 30px;
                box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
                border: 1px solid #333;
            }}
            h1 {{
                color: #ff6b35;
                text-align: center;
                margin-bottom: 30px;
                font-size: 28px;
            }}
            .form-group {{
                margin-bottom: 20px;
            }}
            label {{
                display: block;
                margin-bottom: 8px;
                color: #b0b0b0;
                font-weight: 500;
            }}
            input[type="text"],
            input[type="number"],
            select,
            textarea {{
                width: 100%;
                padding: 12px;
                background: #2d2d2d;
                border: 1px solid #444;
                border-radius: 6px;
                color: #e0e0e0;
                font-size: 16px;
            }}
            input:focus,
            select:focus,
            textarea:focus {{
                outline: none;
                border-color: #ff6b35;
            }}
            textarea {{
                resize: vertical;
                min-height: 100px;
            }}
            button {{
                width: 100%;
                padding: 15px;
                background: #ff6b35;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 18px;
                font-weight: 600;
                cursor: pointer;
                margin-top: 10px;
            }}
            button:hover {{
                background: #e55a2b;
            }}
            .user-info {{
                background: #252525;
                padding: 15px;
                border-radius: 6px;
                margin-bottom: 20px;
                text-align: center;
                border-left: 4px solid #ff6b35;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            {user_info}
            <h1>Add New Film (JWT Protected)</h1>
            <form action="/add-movie" method="post" enctype="multipart/form-data">
                <div class="form-group">
                    <label>Film Name:</label>
                    <input type="text" name="name" required>
                </div>
                <div class="form-group">
                    <label>Director:</label>
                    <input type="text" name="director" required>
                </div>
                <div class="form-group">
                    <label>Release Year:</label>
                    <input type="number" name="year" required>
                </div>
                <div class="form-group">
                    <label>Genre:</label>
                    <input type="text" name="genre" required>
                </div>
                <div class="form-group">
                    <label>Oscar Winner:</label>
                    <select name="is_oscar_winner">
                        <option value="true">Yes</option>
                        <option value="false">No</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>Description:</label>
                    <textarea name="description" rows="4"></textarea>
                </div>
                <div class="form-group">
                    <label>Film Cover:</label>
                    <input type="file" name="image" accept="image/*">
                </div>
                <button type="submit">Add Film</button>
            </form>
        </div>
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
    <head>
        <title>University Info</title>
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }
            body {
                background: linear-gradient(135deg, #0c0c0c 0%, #1a1a1a 100%);
                color: #e0e0e0;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                min-height: 100vh;
                padding: 40px 20px;
            }
            .container {
                max-width: 800px;
                margin: 0 auto;
                background: #1e1e1e;
                border-radius: 15px;
                padding: 40px;
                box-shadow: 0 12px 40px rgba(0, 0, 0, 0.4);
                border: 1px solid #333;
                text-align: center;
            }
            h1 {
                color: #ff6b35;
                font-size: 36px;
                margin-bottom: 30px;
            }
            .university-info {
                background: #252525;
                padding: 25px;
                border-radius: 10px;
                margin: 25px 0;
                border-left: 4px solid #ff6b35;
            }
            .info-item {
                margin: 15px 0;
                font-size: 18px;
            }
            .info-label {
                color: #ff6b35;
                font-weight: bold;
            }
            .university-image {
                max-width: 100%;
                border-radius: 10px;
                margin: 25px 0;
                border: 2px solid #333;
            }
            .back-link {
                display: inline-block;
                margin-top: 20px;
                color: #ff6b35;
                text-decoration: none;
                padding: 12px 24px;
                border: 1px solid #ff6b35;
                border-radius: 6px;
            }
            .back-link:hover {
                background: #ff6b35;
                color: white;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Брянский Государственный Инженерно-Технологический Университет</h1>
            <div class="university-info">
                <div class="info-item">
                    <span class="info-label">Location:</span> Брянск, Россия
                </div>
                <div class="info-item">
                    <span class="info-label">Specialization:</span> Программная инженерия
                </div>
                <div class="info-item">
                    <span class="info-label">Status:</span> Государственный университет
                </div>
            </div>
            <img src="https://avatars.mds.yandex.net/get-altay/226077/2a000001624c61a61a164a00d5e128a9dd2e/orig" 
                alt="Брянский ГИТУ" 
                class="university-image"
                width="400">
            <br>
            <a href="/" class="back-link">Back to Home</a>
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
    description_html = ""
    if movie.get("description"):
        description_html = f'<div class="detail-item"><span class="detail-label">Description:</span> {movie.get("description", "No description")}</div>'
    html_content = f"""
    <html>
    <head>
        <title>{movie['name']}</title>
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            body {{
                background: linear-gradient(135deg, #0c0c0c 0%, #1a1a1a 100%);
                color: #e0e0e0;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                min-height: 100vh;
                padding: 40px 20px;
            }}
            .container {{
                max-width: 800px;
                margin: 0 auto;
                background: #1e1e1e;
                border-radius: 15px;
                padding: 40px;
                box-shadow: 0 12px 40px rgba(0, 0, 0, 0.4);
                border: 1px solid #333;
            }}
            h1 {{
                color: #ff6b35;
                font-size: 32px;
                margin-bottom: 30px;
                text-align: center;
            }}
            .movie-content {{
                display: flex;
                gap: 30px;
                align-items: flex-start;
            }}
            .movie-poster {{
                flex: 0 0 300px;
            }}
            .movie-poster img {{
                width: 100%;
                border-radius: 10px;
                border: 2px solid #333;
            }}
            .movie-details {{
                flex: 1;
            }}
            .detail-item {{
                margin-bottom: 15px;
                padding: 12px;
                background: #252525;
                border-radius: 6px;
                border-left: 4px solid #ff6b35;
            }}
            .detail-label {{
                color: #ff6b35;
                font-weight: bold;
                margin-right: 10px;
            }}
            .action-links {{
                margin-top: 30px;
                text-align: center;
            }}
            .action-link {{
                display: inline-block;
                margin: 0 10px;
                color: #ff6b35;
                text-decoration: none;
                padding: 12px 24px;
                border: 1px solid #ff6b35;
                border-radius: 6px;
            }}
            .action-link:hover {{
                background: #ff6b35;
                color: white;
            }}
            @media (max-width: 768px) {{
                .movie-content {{
                    flex-direction: column;
                }}
                .movie-poster {{
                    flex: none;
                    text-align: center;
                }}
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>{movie['name']}</h1>
            <div class="movie-content">
                <div class="movie-poster">
                    <img src="/movie/{movie_id}/image" alt="{movie['name']}">
                </div>
                <div class="movie-details">
                    <div class="detail-item">
                        <span class="detail-label">Director:</span> {movie['director']}
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Year:</span> {movie.get('year', 'Не указан')}
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Genre:</span> {movie.get('genre', 'Не указан')}
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Budget:</span> ${movie.get('cost', 'Не указан'):,}
                    </div>
                    {description_html}
                </div>
            </div>
            <div class="action-links">
                <a href="/add-movie-form" class="action-link">Add Film</a>
                <a href="/" class="action-link">Home</a>
            </div>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.get("/add-movie-form", response_class=HTMLResponse)
async def add_movie_form():
    html = """
    <html>
    <head>
        <title>Add New Film</title>
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }
            body {
                background: linear-gradient(135deg, #0c0c0c 0%, #1a1a1a 100%);
                color: #e0e0e0;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                min-height: 100vh;
                padding: 20px;
            }
            .container {
                max-width: 600px;
                margin: 0 auto;
                background: #1e1e1e;
                border-radius: 10px;
                padding: 30px;
                box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
                border: 1px solid #333;
            }
            h1 {
                color: #ff6b35;
                text-align: center;
                margin-bottom: 30px;
                font-size: 28px;
            }
            .form-group {
                margin-bottom: 20px;
            }
            label {
                display: block;
                margin-bottom: 8px;
                color: #b0b0b0;
                font-weight: 500;
            }
            input[type="text"],
            input[type="number"],
            select,
            textarea {
                width: 100%;
                padding: 12px;
                background: #2d2d2d;
                border: 1px solid #444;
                border-radius: 6px;
                color: #e0e0e0;
                font-size: 16px;
            }
            input:focus,
            select:focus,
            textarea:focus {
                outline: none;
                border-color: #ff6b35;
            }
            textarea {
                resize: vertical;
                min-height: 100px;
            }
            button {
                width: 100%;
                padding: 15px;
                background: #ff6b35;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 18px;
                font-weight: 600;
                cursor: pointer;
                margin-top: 10px;
            }
            button:hover {
                background: #e55a2b;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Add New Film</h1>
            <form action="/add-movie" method="post" enctype="multipart/form-data">
                <div class="form-group">
                    <label>Film Name:</label>
                    <input type="text" name="name" required>
                </div>
                <div class="form-group">
                    <label>Director:</label>
                    <input type="text" name="director" required>
                </div>
                <div class="form-group">
                    <label>Release Year:</label>
                    <input type="number" name="year" required>
                </div>
                <div class="form-group">
                    <label>Genre:</label>
                    <input type="text" name="genre" required>
                </div>
                <div class="form-group">
                    <label>Oscar Winner:</label>
                    <select name="is_oscar_winner">
                        <option value="true">Yes</option>
                        <option value="false">No</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>Description:</label>
                    <textarea name="description" rows="4"></textarea>
                </div>
                <div class="form-group">
                    <label>Film Cover:</label>
                    <input type="file" name="image" accept="image/*">
                </div>
                <button type="submit">Add Film</button>
            </form>
        </div>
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