"""Metadata-only discovery and conservative eligibility screening."""
from dataclasses import dataclass, asdict
import json
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

@dataclass(frozen=True)
class Publication:
    identifier: str
    title: str
    doi: str | None
    license: str | None
    url: str | None
    status: str
    observed_at: str

def parse_work(work):
    identifier = work.get('id')
    title = work.get('title')
    if not isinstance(identifier,str) or not re.fullmatch(r'https://openalex.org/W[0-9]+',identifier):
        raise ValueError('invalid work id')
    if not isinstance(title,str) or not title.strip():
        raise ValueError('missing title')
    doi = work.get('doi')
    doi = doi.lower().removeprefix('https://doi.org/') if isinstance(doi,str) else None
    if doi and not re.fullmatch(r'10\.[0-9]{4,9}/\S+',doi): doi = None
    loc = work.get('best_oa_location') or {}
    license = loc.get('license')
    url = loc.get('pdf_url')
    if not isinstance(url,str) or urlsplit(url).scheme != 'https' or not urlsplit(url).hostname:
        url = None
    if work.get('is_retracted') is True or work.get('is_pulled') is True:
        status = 'excluded'
    elif (work.get('is_retracted') is False and work.get('is_pulled') is False
          and loc.get('is_oa') is True and license in ('cc-by','cc0') and url):
        status = 'license_review_required'
    else:
        status = 'metadata_only'
    return Publication(identifier,title,doi,license,url,status,datetime.now(timezone.utc).isoformat())

class OpenAlex:
    def __init__(self, limits=None):
        from .config import load_limits
        self.limits = load_limits(overrides=limits)
        self.opener = build_opener(NoRedirect())
    def search(self, query, limit=None):
        if limit is None: limit = self.limits['literature_results']
        if not isinstance(query,str) or not query.strip() or len(query)>500:
            raise ValueError('invalid query')
        if type(limit) is not int or not 1<=limit<=50:
            raise ValueError('invalid limit')
        params = urlencode({'search':query,'per_page':limit,'select':'id,title,doi,is_retracted,is_pulled,best_oa_location'})
        request = Request('https://api.openalex.org/works?'+params,headers={'Accept':'application/json'})
        with self.opener.open(request,timeout=self.limits['metadata_timeout_seconds']) as response:
            raw=response.read(self.limits['metadata_bytes']+1)
        if len(raw)>self.limits['metadata_bytes']: raise ValueError('metadata response too large')
        works=json.loads(raw)['results']
        if not isinstance(works,list) or len(works)>limit: raise ValueError('unexpected result count')
        return tuple(parse_work(w) for w in works)

class LiteratureStore:
    def __init__(self,path):
        self.path=path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS publications (id TEXT PRIMARY KEY, record TEXT NOT NULL)')
    def save(self, publications):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executemany('INSERT INTO publications VALUES (?,?) ON CONFLICT(id) DO UPDATE SET record=excluded.record',[(p.identifier,json.dumps(asdict(p))) for p in publications])
    def load(self):
        with closing(sqlite3.connect(self.path)) as db:
            return tuple(Publication(**json.loads(row[0])) for row in db.execute('SELECT record FROM publications ORDER BY id'))
