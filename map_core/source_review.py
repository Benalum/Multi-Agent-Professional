"""Index locally acquired evidence for human review; never approve training."""
import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from .lesson_engine import load
from .source_intake import BASE, SECTIONS, LICENSE_URL, MAX_BYTES

REPORT_KEYS = {'section','url','sha256','bytes','observed_at','license_reference',
               'license_review_required','candidate_excerpts','status',
               'training_authorized','promotion_authorized'}


def read_report(path):
    with Path(path).open('rb') as f:
        raw = f.read(32769)
    if len(raw)>32768:
        raise ValueError('report too large')
    report = json.loads(raw)
    if not isinstance(report,dict) or set(report)!=REPORT_KEYS:
        raise ValueError('invalid report schema')
    section = report['section']
    if not isinstance(section,str) or section not in SECTIONS or report['url']!=BASE+SECTIONS[section][0]:
        raise ValueError('source URL mismatch')
    if not isinstance(report['sha256'],str) or not re.fullmatch(r'[0-9a-f]{64}',report['sha256']):
        raise ValueError('invalid fingerprint')
    if type(report['bytes']) is not int or not 0<report['bytes']<=MAX_BYTES:
        raise ValueError('invalid document size')
    stamp = report['observed_at']
    if not isinstance(stamp,str) or datetime.fromisoformat(stamp).utcoffset() is None:
        raise ValueError('invalid observation timestamp')
    if report['license_reference']!=LICENSE_URL or report['license_review_required'] is not True:
        raise ValueError('license review required')
    if report['training_authorized'] is not False or report['promotion_authorized'] is not False:
        raise ValueError('unexpected authorization')
    excerpts = report['candidate_excerpts']
    if not isinstance(excerpts,list) or len(excerpts)>3 or any(not isinstance(e,str) or not 1<=len(e.split())<=18 for e in excerpts):
        raise ValueError('invalid excerpts')
    if report['status']!=('review_required' if excerpts else 'no_evidence_found'):
        raise ValueError('inconsistent evidence status')
    return report


def review(lesson_path, report_paths):
    if not 1<=len(report_paths)<=len(SECTIONS):
        raise ValueError('invalid report count')
    reports = {}
    for path in report_paths:
        r = read_report(path)
        if r['url'] in reports:
            raise ValueError('duplicate source report; select one version')
        reports[r['url']] = r
    concepts = []
    for lesson in load(lesson_path):
        prefix = 'OpenStax Chemistry 2e: '
        url = lesson['source'][len(prefix):] if lesson['source'].startswith(prefix) else None
        r = reports.get(url)
        status = 'source_not_acquired' if r is None else ('review_required' if r['candidate_excerpts'] else 'no_evidence_found')
        concepts.append({'concept':lesson['id'],'source_url':url,'status':status,
                         'reported_sha256':r['sha256'] if r else None,
                         'excerpt_count':len(r['candidate_excerpts']) if r else 0})
    return {'concepts':concepts,'reports_loaded':len(reports),
            'concepts_with_candidate_evidence':sum(c['status']=='review_required' for c in concepts),
            'source_integrity_verified':False,'scientific_review_completed':False,
            'license_review_required':True,'training_authorized':False,'promotion_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lessons',required=True)
    p.add_argument('--reports',nargs='+',required=True)
    a=p.parse_args()
    print(json.dumps(review(a.lessons,a.reports),indent=2))


if __name__=='__main__': main()
