"""Local, non-executable checkpoints for the experimental lesson student."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile

from .lesson_engine import Student, load, words

MAX_BYTES = 2_000_000
FORMAT = 'map-lesson-softmax-v1'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode('utf-8')


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def save(lesson_path, checkpoint_path, *, epochs=120):
    lessons = load(lesson_path)
    target = Path(checkpoint_path)
    if target.exists():
        raise FileExistsError('checkpoint already exists')
    student = Student(lessons, epochs=epochs)
    payload = {'format': FORMAT, 'curriculum_sha256': digest(lessons),
               'epochs': epochs, 'ids': student.ids,
               'vocabulary': list(student.index), 'weights': student.weights}
    data = canonical({'payload': payload, 'sha256': digest(payload)})
    if len(data) > MAX_BYTES:
        raise ValueError('checkpoint too large')
    # Publish only a complete file, and never replace an existing version.
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
        temporary = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.link(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
    return {'checkpoint': str(target), 'curriculum_sha256': payload['curriculum_sha256'],
            'parameters': len(student.ids)*(len(student.index)+1),
            'bytes': len(data), 'promotion_authorized': False}


def restore(lesson_path, checkpoint_path):
    lessons = load(lesson_path)
    with Path(checkpoint_path).open('rb') as f:
        raw = f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError('checkpoint too large')
    envelope = json.loads(raw)
    if not isinstance(envelope, dict) or set(envelope)!={'payload','sha256'}:
        raise ValueError('invalid checkpoint envelope')
    p = envelope['payload']
    if not isinstance(p, dict) or set(p)!={'format','curriculum_sha256','epochs','ids','vocabulary','weights'}:
        raise ValueError('invalid checkpoint schema')
    if digest(p)!=envelope['sha256'] or p['format']!=FORMAT:
        raise ValueError('checkpoint integrity or format mismatch')
    if p['curriculum_sha256']!=digest(lessons):
        raise ValueError('curriculum mismatch')
    ids = sorted(l['id'] for l in lessons)
    vocab = sorted(set().union(*(words(q) for l in lessons for q in l['phrases'])))
    if len(vocab)>1000 or p['ids']!=ids or p['vocabulary']!=vocab:
        raise ValueError('model dimensions or vocabulary mismatch')
    if type(p['epochs']) is not int or not 1<=p['epochs']<=300:
        raise ValueError('invalid training metadata')
    weights = p['weights']
    if not isinstance(weights,list) or len(weights)!=len(ids):
        raise ValueError('invalid weight dimensions')
    for row in weights:
        if not isinstance(row,list) or len(row)!=len(vocab)+1:
            raise ValueError('invalid weight dimensions')
        if any(type(w) not in (float,int) or abs(w)>1e6 or not math.isfinite(w) for w in row):
            raise ValueError('invalid weights')
    student = Student.__new__(Student)
    student.lessons = {l['id']:l for l in lessons}
    student.ids = ids
    student.index = {w:i for i,w in enumerate(vocab)}
    student.weights = weights
    return student


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    train = sub.add_parser('train')
    ask = sub.add_parser('ask')
    for parser in (train, ask):
        parser.add_argument('--lessons', required=True)
        parser.add_argument('--checkpoint', required=True)
    train.add_argument('--epochs', type=int, default=120)
    ask.add_argument('--question', required=True)
    ask.add_argument('--values', required=True)
    a = p.parse_args()
    if a.command=='train':
        result = save(a.lessons, a.checkpoint, epochs=a.epochs)
    else:
        result = restore(a.lessons,a.checkpoint).answer(a.question,json.loads(a.values))
    print(json.dumps(result,indent=2))
    return 1 if result.get('status')=='abstain' else 0


if __name__=='__main__': raise SystemExit(main())
