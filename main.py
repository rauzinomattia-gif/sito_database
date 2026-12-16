#importazione librerie
import os
import certifi
from dotenv import load_dotenv
from fastapi import FastAPI
from sqlalchemy import create_engine, text
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse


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

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def home():
    return FileResponse("static/index.html")

@app.get("/tabelle")
def lista_tabelle():
    with engine.connect() as conn:
        righe = conn.execute(text("SHOW TABLES")).fetchall()
    return [r[0] for r in righe]

@app.get("/dati/{tabella}")
def leggi_tabella(tabella: str):
    # solo per test: in produzione valida il nome della tabella!
    with engine.connect() as conn:
        righe = conn.execute(text(f"SELECT * FROM `{tabella}` LIMIT 50")).mappings().all()
    return [dict(r) for r in righe]

