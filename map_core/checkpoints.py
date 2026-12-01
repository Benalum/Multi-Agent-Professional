"""Content-addressed local adapter snapshots; no automatic promotion."""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from contextlib import closing
import sqlite3

class CheckpointStore:
    def __init__(self,root,max_bytes=None,limits=None):
        from .config import load_limits
        if max_bytes is None: max_bytes=load_limits(overrides=limits)['checkpoint_bytes']
        if type(max_bytes) is not int or max_bytes<1: raise ValueError('invalid size limit')
        self.root=Path(root)
        self.root.mkdir(parents=True,exist_ok=True)
        self.max_bytes=max_bytes
        self.db=self.root/'checkpoints.sqlite'
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS snapshots (id TEXT PRIMARY KEY, manifest TEXT NOT NULL)')
    def capture(self,expert,base_model,content,parent=None):
        if not all(isinstance(x,str) and x.strip() for x in (expert,base_model)):
            raise ValueError('invalid identity')
        if not isinstance(content,bytes) or not 0<len(content)<=self.max_bytes:
            raise ValueError('invalid adapter size')
        if parent is not None:
            previous=self.manifest(parent)
            if (previous['expert'],previous['base_model'])!=(expert,base_model):
                raise ValueError('incompatible parent')
        digest=hashlib.sha256(content).hexdigest()
        manifest={'expert':expert,'base_model':base_model,'blob':digest,'bytes':len(content),'parent':parent}
        raw=json.dumps(manifest,sort_keys=True,separators=(',',':'))
        identifier=hashlib.sha256(raw.encode()).hexdigest()
        target=self.root/(digest+'.adapter')
        with tempfile.NamedTemporaryFile(dir=self.root,delete=False) as f:
            temp=Path(f.name)
            try:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
                f.close()
                os.replace(temp,target)
            finally:
                temp.unlink(missing_ok=True)
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute('INSERT OR IGNORE INTO snapshots VALUES (?,?)',(identifier,raw))
        return identifier
    def manifest(self,identifier):
        if not isinstance(identifier,str) or not re.fullmatch('[0-9a-f]{64}',identifier):
            raise ValueError('invalid checkpoint id')
        with closing(sqlite3.connect(self.db)) as db:
            row=db.execute('SELECT manifest FROM snapshots WHERE id=?',(identifier,)).fetchone()
        if row is None: raise KeyError(identifier)
        if hashlib.sha256(row[0].encode()).hexdigest()!=identifier:
            raise ValueError('manifest integrity failure')
        return json.loads(row[0])
    def restore(self,identifier):
        m=self.manifest(identifier)
        if not re.fullmatch('[0-9a-f]{64}',m['blob']): raise ValueError('invalid blob id')
        with (self.root/(m['blob']+'.adapter')).open('rb') as f:
            data=f.read(self.max_bytes+1)
        if len(data)>self.max_bytes or len(data)!=m['bytes'] or hashlib.sha256(data).hexdigest()!=m['blob']:
            raise ValueError('adapter integrity failure')
        return data
