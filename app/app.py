import os
import time

import psycopg2
from flask import Flask, redirect, render_template_string, request

app = Flask(__name__)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "notes-db"),
    "dbname": os.getenv("DB_NAME", "notesdb"),
    "user": os.getenv("DB_USER", "notes"),
    "password": os.getenv("DB_PASSWORD", "notes123"),
}

PAGE = """
<!doctype html>
<html>
<head><title>Notes App</title></head>
<body>
  <h1 id="heading">Notes App</h1>
  <form method="post" action="/add">
    <input id="note-input" name="note" placeholder="Write a note" required>
    <button id="add-btn" type="submit">Add</button>
  </form>
  <ul id="notes">
    {% for n in notes %}<li class="note">{{ n }}</li>{% endfor %}
  </ul>
</body>
</html>
"""


def get_conn(retries=30):
    """Connect to PostgreSQL, retrying while the DB container starts."""
    for _ in range(retries):
        try:
            return psycopg2.connect(**DB_CONFIG)
        except psycopg2.OperationalError:
            time.sleep(2)
    raise RuntimeError("Database not reachable")


def init_db():
    conn = get_conn()
    with conn, conn.cursor() as cur:
        cur.execute(
            "CREATE TABLE IF NOT EXISTS notes ("
            "id SERIAL PRIMARY KEY, content TEXT NOT NULL)"
        )
    conn.close()


init_db()


@app.route("/")
def index():
    conn = get_conn()
    with conn, conn.cursor() as cur:
        cur.execute("SELECT content FROM notes ORDER BY id DESC")
        notes = [r[0] for r in cur.fetchall()]
    conn.close()
    return render_template_string(PAGE, notes=notes)


@app.route("/add", methods=["POST"])
def add():
    text = request.form.get("note", "").strip()
    if text:
        conn = get_conn()
        with conn, conn.cursor() as cur:
            cur.execute("INSERT INTO notes (content) VALUES (%s)", (text,))
        conn.close()
    return redirect("/")


@app.route("/health")
def health():
    conn = get_conn(retries=1)
    with conn, conn.cursor() as cur:
        cur.execute("SELECT 1")
    conn.close()
    return {"status": "ok", "database": "connected"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
