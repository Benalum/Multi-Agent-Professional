"""Append-only research knowledge snapshots; storage is not scientific approval."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
from .lesson_checkpoint import canonical, digest
from .profession_network import configure, identifier

KINDS = {'equation', 'definition', 'rule', 'procedure', 'algorithm', 'empirical_claim'}
TEXT_FIELDS = {'definition': {'statement'}, 'rule': {'condition', 'conclusion'},
               'procedure': {'steps'}, 'algorithm': {'description'},
               'empirical_claim': {'statement', 'scope'}}


def validate(record):
    if not isinstance(record, dict) or set(record) != {'concept','kind','source','source_sha256','content'}:
        raise ValueError('invalid record schema')
    concept, kind, source, fingerprint, content = (record[k] for k in ('concept','kind','source','source_sha256','content'))
    if not identifier(concept) or not isinstance(kind,str) or kind not in KINDS:
        raise ValueError('invalid concept or kind')
    if not isinstance(source,str) or not 1 <= len(source.strip()) <= 500:
        raise ValueError('source reference required')
    if fingerprint is not None and (not isinstance(fingerprint,str) or not re.fullmatch(r'[0-9a-f]{64}',fingerprint)):
        raise ValueError('invalid source fingerprint')
    if not isinstance(content,dict):
        raise ValueError('content must be object')
    if kind == 'equation':
        if set(content) != {'unit','assumptions','phrases','fields','expression'}:
            raise ValueError('invalid equation metadata')
        # Equation records are inert here; only lesson_engine validates executable curricula.
    else:
        if set(content) != TEXT_FIELDS[kind] or any(not isinstance(v,str) or not 1<=len(v.strip())<=4000 for v in content.values()):
            raise ValueError('invalid typed text content')
    raw = canonical(record)
    if len(raw)>16384:
        raise ValueError('record too large')
    return raw.decode('utf-8')


class KnowledgeStore:
    def __init__(self,path):
        self.path = Path(path)
        with closing(sqlite3.connect(self.path)) as db, db:
            for table in ('knowledge_records','knowledge_snapshots'):
                db.execute(f'CREATE TABLE IF NOT EXISTS {table} (digest TEXT PRIMARY KEY, payload TEXT NOT NULL)')
                for action in ('UPDATE','DELETE'):
                    db.execute(f"CREATE TRIGGER IF NOT EXISTS {table}_no_{action.lower()} BEFORE {action} ON {table} BEGIN SELECT RAISE(ABORT,'append only'); END")

    def publish(self, records, professions):
        if not isinstance(records,list) or not 1<=len(records)<=256:
            raise ValueError('invalid record count')
        indexed = {}
        for record in records:
            payload = validate(record)
            concept = record['concept']
            if concept in indexed:
                raise ValueError('duplicate concept in snapshot')
            indexed[concept] = (digest(record),payload)
        if not isinstance(professions,dict) or not 1<=len(professions)<=16:
            raise ValueError('invalid profession count')
        references = {}
        for name, concepts in professions.items():
            if not identifier(name) or not isinstance(concepts,list) or not 1<=len(concepts)<=256 or any(not identifier(c) or c not in indexed for c in concepts) or len(set(concepts))!=len(concepts):
                raise ValueError('invalid profession references')
            references[name] = [indexed[c][0] for c in concepts]
        snapshot = {'schema':1,'professions':references,
                    'records':sorted(v[0] for v in indexed.values())}
        version = digest(snapshot)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executemany('INSERT OR IGNORE INTO knowledge_records VALUES (?,?)',indexed.values())
            db.execute('INSERT OR IGNORE INTO knowledge_snapshots VALUES (?,?)',(version,canonical(snapshot).decode('utf-8')))
        return {'snapshot':version,'unique_records':len(indexed),
                'curriculum_references':sum(map(len,references.values())),
                'training_authorized':False,'promotion_authorized':False}

    def _read(self,table,key):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute(f'SELECT payload FROM {table} WHERE digest=?',(key,)).fetchone()
        if row is None:
            raise KeyError(key)
        value = json.loads(row[0])
        if digest(value)!=key:
            raise ValueError('stored content integrity failure')
        return value

    def record(self,key):
        value = self._read('knowledge_records',key)
        validate(value)
        return value

    def curriculum(self,version,profession):
        snapshot = self._read('knowledge_snapshots',version)
        return [self.record(key) for key in snapshot['professions'][profession]]


def import_network(store,config):
    _,knowledge,curricula,_ = configure(config)
    records = [{'concept':name,'kind':'equation','source':lesson['source'],
                'source_sha256':None,'content':{k:v for k,v in lesson.items() if k not in ('id','source')}}
               for name,lesson in knowledge.items()]
    return store.publish(records,{name:[l['id'] for l in lessons] for name,lessons in curricula.items()})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',default='examples/professions.json')
    p.add_argument('--database',required=True)
    a = p.parse_args()
    print(json.dumps(import_network(KnowledgeStore(a.database),a.config),indent=2))


if __name__=='__main__': main()
