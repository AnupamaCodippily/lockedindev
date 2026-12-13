import os
import psycopg
from fastapi import FastAPI

app = FastAPI()

def conn():
    return psycopg.connect(
        host=os.environ["DB_HOST"], user="notes",
        password=os.environ["DB_PASSWORD"], dbname="notes")

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/notes")
def notes():
    with conn() as c:
        return c.execute("select id, body from notes").fetchall()
