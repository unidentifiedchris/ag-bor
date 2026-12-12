import json
import sqlite3
from pathlib import Path


class Store:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY AUTOINCREMENT, request_hash TEXT NOT NULL, request TEXT NOT NULL, response TEXT NOT NULL)")

    def connect(self):
        return sqlite3.connect(self.directory / "traces.sqlite3")

    def get(self, key):
        with self.connect() as db:
            row = db.execute("SELECT response FROM runs WHERE request_hash = ? ORDER BY id DESC LIMIT 1", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def save(self, key, request, response):
        with self.connect() as db:
            db.execute("INSERT INTO runs (request_hash, request, response) VALUES (?, ?, ?)", (key, json.dumps(request), json.dumps(response)))

    def traces(self, execution_id):
        with self.connect() as db:
            rows = db.execute("""
                SELECT request, response FROM runs
                WHERE json_extract(request, '$.execution_id') IS NOT NULL
                AND (? IS NULL OR json_extract(request, '$.execution_id') = ?)
                ORDER BY id DESC LIMIT 100
            """, (execution_id, execution_id)).fetchall()
        return [{"request": json.loads(req), "response": json.loads(res)} for req, res in rows]
