"""Opt-in local archive of unreviewed source bytes; never execute or train on HTML."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3

from .lesson_checkpoint import canonical, digest
from .source_manifest import inspect, MAX_BYTES

MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
MAX_RECEIPTS = 256


class SourceArchive:
    def __init__(self, path):
        self.path = Path(path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS source_bytes (sha TEXT PRIMARY KEY, raw BLOB NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS source_receipts (sha TEXT PRIMARY KEY, payload TEXT NOT NULL)')
            for table in ('source_bytes','source_receipts'):
                for action in ('UPDATE','DELETE'):
                    db.execute(f"CREATE TRIGGER IF NOT EXISTS {table}_no_{action.lower()} BEFORE {action} ON {table} BEGIN SELECT RAISE(ABORT,'append only'); END")

    def capture(self, spec, raw):
        evidence = inspect(spec, raw)
        if evidence['status'] != 'review_required':
            raise ValueError('no candidate evidence to archive')
        key = evidence['source_sha256']
        receipt = digest(evidence)
        payload = canonical(evidence).decode('utf-8')
        if len(payload.encode('utf-8')) > 65536:
            raise ValueError('evidence report too large')
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('INSERT OR IGNORE INTO source_bytes VALUES (?,?)',(key,raw))
            db.execute('INSERT OR IGNORE INTO source_receipts VALUES (?,?)',(receipt,payload))
            existing = db.execute('SELECT raw FROM source_bytes WHERE sha=?',(key,)).fetchone()[0]
            saved = db.execute('SELECT payload FROM source_receipts WHERE sha=?',(receipt,)).fetchone()[0]
            if existing != raw or saved != payload:
                raise ValueError('archive integrity mismatch')
            if db.execute('SELECT coalesce(sum(length(raw)),0) FROM source_bytes').fetchone()[0] > MAX_ARCHIVE_BYTES or db.execute('SELECT count(*) FROM source_receipts').fetchone()[0] > MAX_RECEIPTS:
                raise ValueError('archive quota exceeded')
        return dict(evidence, archive_receipt_sha256=receipt)

    def read(self, spec, receipt):
        if not isinstance(receipt,str) or not re.fullmatch(r'[0-9a-f]{64}',receipt):
            raise ValueError('invalid archive receipt')
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute('SELECT payload FROM source_receipts WHERE sha=?',(receipt,)).fetchone()
            if row is None:
                raise KeyError(receipt)
            if len(row[0].encode('utf-8')) > 65536:
                raise ValueError('oversized receipt')
            report = json.loads(row[0])
            if digest(report) != receipt:
                raise ValueError('receipt integrity mismatch')
            raw_row = db.execute('SELECT raw FROM source_bytes WHERE sha=? AND length(raw)<=?',(report['source_sha256'],MAX_BYTES)).fetchone()
            if raw_row is None:
                raise ValueError('missing or oversized source bytes')
        raw = raw_row[0]
        if not isinstance(raw,bytes) or hashlib.sha256(raw).hexdigest()!=report['source_sha256'] or inspect(spec,raw)!=report:
            raise ValueError('source or specification integrity mismatch')
        return raw
