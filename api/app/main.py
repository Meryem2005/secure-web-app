import os
from datetime import datetime, timedelta, timezone

import jwt
import psycopg2
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext
from pydantic import BaseModel

app = FastAPI(title="Secure API")
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer = HTTPBearer(auto_error=False)
SECRET = os.environ["JWT_SECRET"]


def db():
    return psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )


class Register(BaseModel):
    username: str
    password: str


class Login(BaseModel):
    username: str
    password: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/register", status_code=201)
def register(data: Register):
    conn = db()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users(username, password_hash, role) VALUES (%s,%s,'user')",
                (data.username, pwd.hash(data.password)),
            )
    except psycopg2.errors.UniqueViolation:
        raise HTTPException(409, "Utilisateur existant")
    finally:
        conn.close()
    return {"message": "créé"}


@app.post("/login")
def login(data: Login):
    conn = db()
    with conn, conn.cursor() as cur:
        cur.execute(
            "SELECT password_hash, role FROM users WHERE username=%s", (data.username,)
        )
        row = cur.fetchone()
    conn.close()
    if not row or not pwd.verify(data.password, row[0]):
        raise HTTPException(401, "Identifiants invalides")
    token = jwt.encode(
        {
            "sub": data.username,
            "role": row[1],
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        },
        SECRET,
        algorithm="HS256",
    )
    return {"access_token": token, "token_type": "bearer"}


def current_user(cred: HTTPAuthorizationCredentials = Depends(bearer)):
    if cred is None:
        raise HTTPException(401, "Non authentifié")
    try:
        return jwt.decode(cred.credentials, SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Token invalide ou expiré")


def admin_only(user=Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Accès réservé aux administrateurs")
    return user


@app.get("/me")
def me(user=Depends(current_user)):
    return {"username": user["sub"], "role": user["role"]}


@app.get("/admin")
def admin(user=Depends(admin_only)):
    return {"message": f"Bienvenue admin {user['sub']}"}