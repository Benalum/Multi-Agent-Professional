"""Execute one bounded academic metadata discovery proposal; never authorize training."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from contextlib import closing
from urllib.error import URLError
from urllib.request import build_opener, ProxyHandler
from .education_jobs import plan
from .lesson_checkpoint import digest, canonical
from .literature import OpenAlex, NoRedirect, Publication
from .profession_gaps import GapStore
from .profession_network import identifier

MAX_REPORTS = 1000
MAX_RESULTS = 5


def select_job(store, taxonomy, manifest, profession, candidates=()):
    if not identifier(profession):
        raise ValueError('invalid profession')
    jobs = plan(store, taxonomy, manifest, candidates, max_jobs=32)['jobs']
    job = next((j for j in jobs if j['profession'] == profession), None)
    if job is None or job['action'] != 'discover_academic_sources':
        raise ValueError('profession has no current discovery proposal')
    # Send only reviewed taxonomy terms, never raw user questions or hashes.
    query = profession.replace('_', ' ') + ' ' + job['search_terms'][-1]
    if len(query)>500:
        raise ValueError('query too long')
    return job, query


class DiscoveryStore:
    def __init__(self, path):
        self.path = Path(path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS discovery_reports (digest TEXT PRIMARY KEY, job TEXT NOT NULL, payload TEXT NOT NULL)')
            for action in ('UPDATE','DELETE'):
                db.execute(f"CREATE TRIGGER IF NOT EXISTS discovery_no_{action.lower()} BEFORE {action} ON discovery_reports BEGIN SELECT RAISE(ABORT,'append only'); END")

    def append(self, report):
        payload = canonical(report)
        if len(payload)>65536:
            raise ValueError('report too large')
        key = digest(report)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('INSERT OR IGNORE INTO discovery_reports VALUES (?,?,?)',(key, report['job_id'], payload.decode('utf-8')))
            if db.execute('SELECT count(*) FROM discovery_reports').fetchone()[0]>MAX_REPORTS:
                raise ValueError('discovery report quota exceeded')
        return key

    def read(self,key):
        with closing(sqlite3.connect(self.path)) as db:
            row=db.execute('SELECT payload FROM discovery_reports WHERE digest=?',(key,)).fetchone()
        if row is None:
            raise KeyError(key)
        report=json.loads(row[0])
        if digest(report)!=key:
            raise ValueError('report integrity failure')
        return report


def run(store, taxonomy, manifest, profession, *, output=None, execute=False, client=None, candidates=()):
    job, query = select_job(store, taxonomy, manifest, profession, candidates)
    report = {'job_id':job['job_id'],'taxonomy_sha256':job['taxonomy_sha256'],
              'profession':profession,'query':query,'max_results':MAX_RESULTS,
              'training_authorized':False,'promotion_authorized':False}
    if not execute:
        return dict(report,status='dry_run')
    if output is None:
        raise ValueError('execution requires report store')
    if client is None:
        client = OpenAlex({'literature_results':MAX_RESULTS})
        client.opener = build_opener(ProxyHandler({}), NoRedirect())
    report['observed_at']=datetime.now(timezone.utc).isoformat()
    try:
        found=client.search(query,MAX_RESULTS)
        if not isinstance(found,(tuple,list)) or len(found)>MAX_RESULTS or any(not isinstance(p,Publication) for p in found):
            raise ValueError('invalid publication results')
        seen=set()
        records=[]
        for p in found:
            if p.status not in ('excluded','metadata_only','license_review_required'):
                raise ValueError('invalid publication status')
            if p.identifier not in seen:
                seen.add(p.identifier)
                records.append(asdict(p))
        # Conflicting duplicate metadata is rejected rather than trusting first result.
        if any(asdict(p)!=next(r for r in records if r['identifier']==p.identifier) for p in found):
            raise ValueError('conflicting duplicate publication')
        report['publications']=records
        report['status']='review_required' if any(p['status']!='excluded' for p in records) else 'no_candidates'
    except (URLError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        report['status']='discovery_failed'
        report['error_type']=type(exc).__name__
    key=output.append(report)
    return dict(report,report_sha256=key)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--database',default='local_runs/profession_gaps.sqlite')
    p.add_argument('--reports',default='local_runs/discovery.sqlite')
    p.add_argument('--taxonomy',default='examples/profession_taxonomy.json')
    p.add_argument('--manifest',default='examples/expansion_sources.json')
    p.add_argument('--profession',required=True)
    p.add_argument('--candidate',action='append',default=[])
    p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    if not Path(a.database).is_file():
        p.error('gap database does not exist')
    report=run(GapStore(a.database),a.taxonomy,a.manifest,a.profession,
               output=DiscoveryStore(a.reports) if a.execute else None,
               execute=a.execute,candidates=a.candidate)
    print(json.dumps(report,indent=2))
    return 1 if report['status'] in ('discovery_failed','no_candidates') else 0


if __name__=='__main__': raise SystemExit(main())
