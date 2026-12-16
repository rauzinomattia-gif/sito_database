import os
import bcrypt
import certifi
from dotenv import load_dotenv
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from starlette.middleware.sessions import SessionMiddleware

load_dotenv()

url = (
    f"mysql+pymysql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
)
engine = create_engine(
    url,
    connect_args={"ssl": {"ca": certifi.where()}},
    pool_pre_ping=True,
)

app = FastAPI()
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SECRET_KEY"),
    max_age=60 * 60 * 8,   # il cookie dura 8 ore
    same_site="lax",
    https_only=False,      # True quando il sito è online con HTTPS
)
app.mount("/static", StaticFiles(directory="static"), name="static")


def loggato(request: Request) -> bool:
    return "user_id" in request.session


# ---------- pagine ----------
@app.get("/")
def home(request: Request):
    if not loggato(request):
        return RedirectResponse("/signin", status_code=303)
    return FileResponse("pagine/index.html")


@app.get("/signin")
def pagina_signin():
    return FileResponse("pagine/signin.html")


@app.get("/signup")
def pagina_signup():
    return FileResponse("pagine/signup.html")


# ---------- registrazione / login / logout ----------
@app.post("/signup")
def signup(username: str = Form(...), email: str = Form(...), password: str = Form(...)):
    if len(password) < 8:
        return RedirectResponse("/signup?errore=Password troppo corta (minimo 8 caratteri)", status_code=303)

    hash_pw = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    try:
        with engine.begin() as conn:
            conn.execute(
                text("INSERT INTO utenti (username, email, password_hash) VALUES (:u, :e, :p)"),
                {"u": username.strip(), "e": email.strip().lower(), "p": hash_pw},
            )
    except IntegrityError:
        return RedirectResponse("/signup?errore=Username o email già in uso", status_code=303)

    return RedirectResponse("/signin?ok=Registrazione completata, ora accedi", status_code=303)


@app.post("/signin")
def signin(request: Request, username: str = Form(...), password: str = Form(...)):
    with engine.connect() as conn:
        utente = conn.execute(
            text("SELECT id, username, password_hash FROM utenti WHERE username = :u"),
            {"u": username.strip()},
        ).mappings().first()

    if not utente or not bcrypt.checkpw(password.encode(), utente["password_hash"].encode()):
        return RedirectResponse("/signin?errore=Credenziali non valide", status_code=303)

    request.session["user_id"] = utente["id"]
    request.session["username"] = utente["username"]
    return RedirectResponse("/", status_code=303)


@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/signin", status_code=303)


# ---------- dati (solo lettura, protetti dal cookie) ----------
@app.get("/tabelle")
def lista_tabelle(request: Request):
    if not loggato(request):
        raise HTTPException(status_code=401, detail="Non autenticato")
    with engine.connect() as conn:
        righe = conn.execute(text("SHOW TABLES")).fetchall()
    return [r[0] for r in righe if r[0] != "utenti"]


@app.get("/dati/{tabella}")
def leggi_tabella(tabella: str, request: Request):
    if not loggato(request):
        raise HTTPException(status_code=401, detail="Non autenticato")
    with engine.connect() as conn:
        esistenti = [r[0] for r in conn.execute(text("SHOW TABLES")).fetchall()]
        if tabella not in esistenti or tabella == "utenti":
            raise HTTPException(status_code=404, detail="Tabella non trovata")
        righe = conn.execute(text(f"SELECT * FROM `{tabella}` LIMIT 200")).mappings().all()
    return [dict(r) for r in righe]