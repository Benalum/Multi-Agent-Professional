"""Bounded, persistent observations of unmet expertise; no training authorization."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
from .profession_network import identifier

MAX_OBSERVATIONS = 10000
REASONS = {'education_required','coordination_required','budget_deferred','taxonomy_gap'}


def fingerprint(value):
    return isinstance(value,str) and re.fullmatch(r'[0-9a-f]{64}',value) is not None


class GapStore:
    def __init__(self,path):
        self.path = Path(path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('''CREATE TABLE IF NOT EXISTS observations (
                taxonomy TEXT NOT NULL, profession TEXT NOT NULL, reason TEXT NOT NULL,
                question TEXT NOT NULL, PRIMARY KEY(taxonomy,profession,reason,question))''')

    def record(self, proposal, unresolved):
        taxonomy, question = proposal['taxonomy_sha256'],proposal['question_sha256']
        if not fingerprint(taxonomy) or not fingerprint(question):
            raise ValueError('invalid observation fingerprint')
        requested = {r['id']:r['status'] for r in proposal['requested']}
        deferred = proposal['deferred']
        if not isinstance(unresolved,list) or len(unresolved)>32 or any(not identifier(n) or n not in requested for n in unresolved):
            raise ValueError('invalid unresolved professions')
        if not isinstance(deferred,list) or len(deferred)>128 or any(not identifier(n) for n in deferred):
            raise ValueError('invalid deferred professions')
        gaps = {(n,requested[n]) for n in unresolved} | {(n,'budget_deferred') for n in deferred}
        if proposal['status']=='taxonomy_gap':
            gaps.add(('unclassified','taxonomy_gap'))
        if any(reason not in REASONS for _,reason in gaps):
            raise ValueError('invalid gap reason')
        rows = [(taxonomy,name,reason,question) for name,reason in sorted(gaps)]
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            before = db.execute('SELECT count(*) FROM observations').fetchone()[0]
            db.executemany('INSERT OR IGNORE INTO observations VALUES (?,?,?,?)',rows)
            after = db.execute('SELECT count(*) FROM observations').fetchone()[0]
            if after>MAX_OBSERVATIONS:
                raise ValueError('gap observation quota exceeded')
        return {'new_observations':after-before,'total_observations':after,'training_authorized':False,'promotion_authorized':False}

    def priorities(self, taxonomy=None, limit=32):
        if type(limit) is not int or not 1<=limit<=128 or (taxonomy is not None and not fingerprint(taxonomy)):
            raise ValueError('invalid priority filter')
        query = 'SELECT taxonomy,profession,reason,count(*) FROM observations'
        params = []
        if taxonomy is not None:
            query += ' WHERE taxonomy=?'
            params.append(taxonomy)
        query += ' GROUP BY taxonomy,profession,reason ORDER BY count(*) DESC, taxonomy,profession,reason LIMIT ?'
        params.append(limit)
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute(query,params).fetchall()
        return {'historical_gaps':[{'taxonomy_sha256':t,'profession':p,'reason':r,'distinct_requests':n} for t,p,r,n in rows],
                'training_authorized':False,'promotion_authorized':False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--database',default='local_runs/profession_gaps.sqlite')
    p.add_argument('--taxonomy-sha256')
    p.add_argument('--limit',type=int,default=32)
    a = p.parse_args()
    if not Path(a.database).is_file():
        p.error('gap database does not exist; run recruitment first')
    print(json.dumps(GapStore(a.database).priorities(a.taxonomy_sha256,a.limit),indent=2))


if __name__=='__main__': main()
