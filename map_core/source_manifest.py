"""Configuration-driven candidate acquisition for multiple professions (OpenStax only)."""
import argparse
import hashlib
import json
import re
from urllib.request import Request, build_opener, ProxyHandler
from .lesson_checkpoint import digest
from .profession_network import identifier, read_json
from .source_intake import MAX_BYTES, NoRedirect, Paragraphs
from .source_equations import MathCandidates

ROOT = 'https://openstax.org/books/'
SLUG = r'[a-z0-9]+(?:-[a-z0-9]+)*'
KEYS = {'id','book','page','professions','concepts','marker','expected_sha256'}


def validate(spec):
    if not isinstance(spec,dict) or set(spec)!=KEYS or not identifier(spec['id']):
        raise ValueError('invalid source specification')
    for key in ('book','page'):
        if not isinstance(spec[key],str) or len(spec[key])>160 or not re.fullmatch(SLUG,spec[key]):
            raise ValueError('invalid OpenStax path')
    for key in ('professions','concepts'):
        items = spec[key]
        if not isinstance(items,list) or not 1<=len(items)<=32 or any(not identifier(x) for x in items) or len(set(items))!=len(items):
            raise ValueError('invalid source associations')
    marker = spec['marker']
    if not isinstance(marker,str) or not 1<=len(marker.strip())<=100:
        raise ValueError('invalid evidence marker')
    pin = spec['expected_sha256']
    if pin is not None and (not isinstance(pin,str) or not re.fullmatch(r'[0-9a-f]{64}',pin)):
        raise ValueError('invalid source pin')
    return ROOT+spec['book']+'/pages/'+spec['page']


def load_manifest(path):
    records = read_json(path)
    if not isinstance(records,list) or not 1<=len(records)<=32:
        raise ValueError('invalid manifest size')
    sources, urls = {}, set()
    for spec in records:
        url = validate(spec)
        if spec['id'] in sources or url in urls:
            raise ValueError('duplicate source identity or URL')
        sources[spec['id']] = spec
        urls.add(url)
    return sources


def inspect(spec, raw):
    url = validate(spec)
    if not isinstance(raw,bytes) or not 0<len(raw)<=MAX_BYTES:
        raise ValueError('invalid document size')
    fingerprint = hashlib.sha256(raw).hexdigest()
    if spec['expected_sha256'] is not None and fingerprint!=spec['expected_sha256']:
        raise ValueError('pinned source changed')
    html = raw.decode('utf-8',errors='strict')
    paragraphs, math = Paragraphs(), MathCandidates()
    for parser in (paragraphs,math):
        parser.feed(html)
        parser.close()
    matches = sum(spec['marker'].casefold() in p.casefold() for p in paragraphs.paragraphs)
    return {'source_id':spec['id'],'url':url,'source_sha256':fingerprint,'bytes':len(raw),
            'spec_sha256':digest(spec),'professions':spec['professions'],'candidate_concepts':spec['concepts'],
            'matching_paragraphs':matches,'equation_candidates':math.results,
            'alternate_candidates':math.alternatives,'pin_matched':spec['expected_sha256'] is not None,
            'license_reference':ROOT+spec['book']+'/pages/preface',
            'status':'review_required' if matches or math.results or math.alternatives else 'no_evidence_found',
            'scientific_review_completed':False,'license_review_required':True,
            'training_authorized':False,'promotion_authorized':False}


def acquire(spec, *, opener=None, archive=None):
    url = validate(spec)
    if opener is None:
        opener = build_opener(ProxyHandler({}),NoRedirect())
    request = Request(url,headers={'User-Agent':'MAP-research/0.1','Accept':'text/html','Accept-Encoding':'identity'})
    with opener.open(request,timeout=20) as response:
        if response.geturl()!=url or response.headers.get_content_type()!='text/html' or response.headers.get('Content-Encoding','identity').lower()!='identity':
            raise ValueError('unexpected source response')
        raw = response.read(MAX_BYTES+1)
    return inspect(spec,raw) if archive is None else archive.capture(spec,raw)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',default='examples/profession_sources.json')
    p.add_argument('--source')
    p.add_argument('--execute',action='store_true')
    p.add_argument('--archive',help='opt-in local SQLite research archive')
    a = p.parse_args()
    sources = load_manifest(a.manifest)
    if a.source is not None and a.source not in sources:
        p.error('unknown source')
    if a.execute and a.source is None:
        p.error('execution requires one explicit source')
    if a.archive and not a.execute:
        p.error('archiving requires explicit execution')
    archive = None
    if a.archive:
        from .source_archive import SourceArchive
        archive = SourceArchive(a.archive)
    result = acquire(sources[a.source],archive=archive) if a.execute else {
        'status':'dry_run','sources':[{'id':s['id'],'url':validate(s),'professions':s['professions']} for s in sources.values() if a.source is None or s['id']==a.source],
        'training_authorized':False,'promotion_authorized':False}
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
