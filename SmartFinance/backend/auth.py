import os, jwt
from datetime import datetime, timedelta, timezone
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from backend.database import get_db

SECRET = os.environ.get("JWT_SECRET", "local-development-secret-change-before-sharing")
ALGORITHM = "HS256"

def register_user(username, password):
    username, password = (username or "").strip(), password or ""
    if len(username) < 3:
        raise ValueError("Username must be at least 3 characters.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")
    db = get_db()
    try:
        cur = db.execute("INSERT INTO users(username,password_hash) VALUES(?,?)",
                         (username, generate_password_hash(password)))
        db.commit()
        return {"id": cur.lastrowid, "username": username}
    except Exception as e:
        if "UNIQUE" in str(e):
            raise ValueError("That username is already registered.")
        raise
    finally:
        db.close()

def login_user(username, password):
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE username=?", ((username or "").strip(),)).fetchone()
    db.close()
    if not row or not check_password_hash(row["password_hash"], password or ""):
        raise ValueError("Invalid username or password.")
    now = datetime.now(timezone.utc)
    token = jwt.encode({"sub": str(row["id"]), "iat": now, "exp": now + timedelta(hours=4)},
                       SECRET, algorithm=ALGORITHM)
    return {"token": token, "user": {"id": row["id"], "username": row["username"]}}

def token_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        header = __import__("flask").request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return {"error": "Authentication required"}, 401
        try:
            payload = jwt.decode(header[7:], SECRET, algorithms=[ALGORITHM])
            user_id = int(payload["sub"])
        except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
            return {"error": "Invalid or expired token"}, 401
        return fn(user_id, *args, **kwargs)
    return wrapper
