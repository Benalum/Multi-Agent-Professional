"""Transactional local registry snapshots."""
import json
import sqlite3
from contextlib import closing
from . import Expert, Registry

class RegistryStore:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS experts (name TEXT PRIMARY KEY, topics TEXT NOT NULL, competency REAL NOT NULL CHECK(competency BETWEEN 0 AND 1))')
    def save(self, registry):
        rows = [(e.name, json.dumps(sorted(e.topics)), e.competency) for e in registry.experts.values()]
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('DELETE FROM experts')
            db.executemany('INSERT INTO experts VALUES (?, ?, ?)', rows)
    def load(self):
        registry = Registry()
        with closing(sqlite3.connect(self.path)) as db:
            for name, topics, competency in db.execute('SELECT name, topics, competency FROM experts ORDER BY name'):
                decoded = json.loads(topics)
                if not isinstance(decoded, list) or not all(isinstance(t, str) and t for t in decoded):
                    raise ValueError('invalid stored topics')
                registry.register(Expert(name, frozenset(decoded), competency))
        return registry
