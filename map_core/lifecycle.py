"""Trusted operator checkpoint selection; not automatic promotion or loading."""
import sqlite3
from contextlib import closing

class Lifecycle:
    def __init__(self,path,checkpoints):
        self.path=path
        self.checkpoints=checkpoints
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS selections (seq INTEGER PRIMARY KEY, expert TEXT NOT NULL, checkpoint TEXT NOT NULL, previous TEXT, action TEXT NOT NULL, approval TEXT NOT NULL)')
    def current(self,expert):
        with closing(sqlite3.connect(self.path)) as db:
            row=db.execute('SELECT checkpoint FROM selections WHERE expert=? ORDER BY seq DESC LIMIT 1',(expert,)).fetchone()
        return row[0] if row else None
    def select(self,expert,checkpoint,*,expected_current,approval,action='select'):
        if not isinstance(approval,str) or not approval.strip():
            raise ValueError('operator approval reference required')
        if action not in ('select','rollback'): raise ValueError('invalid action')
        m=self.checkpoints.manifest(checkpoint)
        if m['expert']!=expert: raise ValueError('expert mismatch')
        self.checkpoints.restore(checkpoint)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT checkpoint,previous FROM selections WHERE expert=? ORDER BY seq DESC LIMIT 1',(expert,)).fetchone()
            current=row[0] if row else None
            if current!=expected_current: raise ValueError('stale selection')
            if checkpoint==current: raise ValueError('already selected')
            if action=='rollback' and (not row or row[1]!=checkpoint):
                raise ValueError('rollback must target previous selection')
            if current and self.checkpoints.manifest(current)['base_model']!=m['base_model']:
                raise ValueError('base model mismatch')
            db.execute('INSERT INTO selections(expert,checkpoint,previous,action,approval) VALUES (?,?,?,?,?)',(expert,checkpoint,current,action,approval))
    def history(self,expert):
        with closing(sqlite3.connect(self.path)) as db:
            return tuple(db.execute('SELECT checkpoint,previous,action,approval FROM selections WHERE expert=? ORDER BY seq',(expert,)))
