"""Local curriculum planning and content fingerprints, not training approval."""
from dataclasses import dataclass
from contextlib import closing
import sqlite3
import hashlib
import re

@dataclass(frozen=True)
class Assignment:
    expert: str
    publication: str
    topic: str
    status: str
    digest: str | None

class EducationStore:
    def __init__(self,path,limits=None):
        from .config import load_limits
        self.limits=load_limits(overrides=limits)
        self.path=path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS curriculum (
                expert TEXT NOT NULL, publication TEXT NOT NULL, topic TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('planned','fingerprinted')),
                digest TEXT, PRIMARY KEY(expert,publication,topic))""")
    def plan(self,expert,publication,topic):
        if not all(isinstance(x,str) and x.strip() for x in (expert,topic)):
            raise ValueError('invalid curriculum')
        if publication.status == 'excluded':
            raise ValueError('excluded publication')
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT OR IGNORE INTO curriculum VALUES (?,?,?,'planned',NULL)",
                       (expert,publication.identifier,topic))
    def fingerprint(self,expert,publication,topic,content):
        if publication.status != 'license_review_required':
            raise ValueError('publication not eligible for review')
        if not isinstance(content,bytes) or not 0<len(content)<=self.limits['document_bytes']:
            raise ValueError('invalid content size')
        digest=hashlib.sha256(content).hexdigest()
        with closing(sqlite3.connect(self.path)) as db, db:
            row=db.execute('SELECT status,digest FROM curriculum WHERE expert=? AND publication=? AND topic=?',
                           (expert,publication.identifier,topic)).fetchone()
            if row is None: raise ValueError('assignment missing')
            if row[1] is not None and row[1]!=digest:
                raise ValueError('content changed; revision required')
            db.execute("UPDATE curriculum SET status='fingerprinted',digest=? WHERE expert=? AND publication=? AND topic=?",
                       (digest,expert,publication.identifier,topic))
        return digest
    def transcript(self,expert):
        with closing(sqlite3.connect(self.path)) as db:
            return tuple(Assignment(*row) for row in db.execute(
                'SELECT expert,publication,topic,status,digest FROM curriculum WHERE expert=? ORDER BY topic,publication',(expert,)))
    def unique_content(self,expert):
        return frozenset(a.digest for a in self.transcript(expert) if a.digest)

def plan_curriculum(store,expert,publications,limit=None):
    if limit is None: limit=store.limits['curriculum_assignments']
    if type(limit) is not int or not 0<=limit<=50:
        raise ValueError('invalid assignment limit')
    count=0
    for p in publications:
        if count>=limit: break
        if p.status=='excluded': continue
        topics=sorted(expert.topics & set(re.findall(r'\w+',p.title.lower())))
        if topics:
            store.plan(expert.name,p,topics[0])
            count+=1
    return count
