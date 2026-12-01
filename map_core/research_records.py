"""Local experiment records and preliminary contamination screening."""
import hashlib
import json
import sqlite3
from contextlib import closing
from .evaluation import normalize

def screen_training(texts, exam_items):
    """Detect normalized literal question overlap; not semantic leakage detection."""
    questions = tuple(normalize(i.question) for i in exam_items)
    if not questions or any(not q for q in questions):
        raise ValueError('invalid protected questions')
    findings=[]
    for index,text in enumerate(texts):
        if not isinstance(text,str) or not text.strip():
            raise ValueError('invalid training text')
        normalized=normalize(text)
        if any(q in normalized for q in questions):
            findings.append(index)
    return tuple(findings)

def canonical(report):
    return json.dumps(report,sort_keys=True,separators=(',',':'),allow_nan=False)

class ExperimentStore:
    def __init__(self,path):
        self.path=path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS experiments (digest TEXT PRIMARY KEY, report TEXT NOT NULL)')
            db.execute("""CREATE TRIGGER IF NOT EXISTS experiments_no_update
                BEFORE UPDATE ON experiments BEGIN SELECT RAISE(ABORT,'append only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS experiments_no_delete
                BEFORE DELETE ON experiments BEGIN SELECT RAISE(ABORT,'append only'); END""")
    def append(self,report):
        if not isinstance(report,dict): raise ValueError('report must be object')
        if not {'exam_sha256','model','mode','limits','accuracy','total'} <= report.keys():
            raise ValueError('missing report fields')
        payload=canonical(report)
        digest=hashlib.sha256(payload.encode()).hexdigest()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('INSERT OR IGNORE INTO experiments VALUES (?,?)',(digest,payload))
        return digest
    def load(self,digest):
        with closing(sqlite3.connect(self.path)) as db:
            row=db.execute('SELECT report FROM experiments WHERE digest=?',(digest,)).fetchone()
        if row is None: raise KeyError(digest)
        if hashlib.sha256(row[0].encode()).hexdigest()!=digest:
            raise ValueError('report integrity failure')
        return json.loads(row[0])
