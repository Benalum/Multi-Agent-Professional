"""Restore or train a content-addressed, unapproved definition specialist."""
import json
import math
import os
from pathlib import Path
import tempfile
from .lesson_engine import Student, words
from .lesson_checkpoint import canonical, digest, MAX_BYTES
from .profession_network import identifier

FORMAT = 'map-definition-cache-v1'


def get_candidate(root, name, records, keys, *, restore_only=False):
    if not identifier(name) or not 2 <= len(keys) <= 16:
        raise ValueError('invalid candidate identity or curriculum')
    lessons = [{'id': key, 'phrases': records[key][1]} for key in keys]
    ids = sorted(keys)
    vocabulary = sorted(set().union(*(words(p) for l in lessons for p in l['phrases'])))
    if len(vocabulary) > 1000 or len(set(ids)) != len(ids):
        raise ValueError('invalid candidate dimensions')
    binding = {'format': FORMAT, 'profession': name, 'epochs': 120,
               'curriculum_sha256': digest([records[k] for k in keys]),
               'ids': ids, 'vocabulary': vocabulary}
    root = Path(root)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = root / (digest(binding)+'.json')

    def restore():
        with path.open('rb') as f:
            raw = f.read(MAX_BYTES+1)
        if len(raw) > MAX_BYTES:
            raise ValueError('candidate checkpoint too large')
        envelope = json.loads(raw)
        if not isinstance(envelope,dict) or set(envelope) != {'payload','sha256'}:
            raise ValueError('invalid candidate envelope')
        payload = envelope['payload']
        if not isinstance(payload,dict) or set(payload) != {'binding','weights'} or payload['binding'] != binding or digest(payload) != envelope['sha256']:
            raise ValueError('candidate integrity or curriculum mismatch')
        weights = payload['weights']
        if not isinstance(weights,list) or len(weights) != len(ids):
            raise ValueError('invalid candidate weight dimensions')
        for row in weights:
            if not isinstance(row,list) or len(row) != len(vocabulary)+1:
                raise ValueError('invalid candidate weight dimensions')
            if any(type(w) not in (int,float) or abs(w)>1e6 or not math.isfinite(w) for w in row):
                raise ValueError('invalid candidate weights')
        student = Student.__new__(Student)
        student.lessons = {l['id']:l for l in lessons}
        student.ids = ids
        student.index = {w:i for i,w in enumerate(vocabulary)}
        student.weights = weights
        return student

    if path.exists():
        return restore(), path, 'restored'
    if restore_only:
        raise FileNotFoundError('candidate must be trained before evaluation')
    student = Student(lessons, epochs=120)
    payload = {'binding':binding,'weights':student.weights}
    data = canonical({'payload':payload,'sha256':digest(payload)})
    if len(data)>MAX_BYTES:
        raise ValueError('candidate checkpoint too large')
    with tempfile.NamedTemporaryFile(dir=root,delete=False) as f:
        temporary = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            try:
                os.link(temporary,path)
            except FileExistsError:
                return restore(), path, 'restored'
        finally:
            temporary.unlink(missing_ok=True)
    return restore(), path, 'trained'
