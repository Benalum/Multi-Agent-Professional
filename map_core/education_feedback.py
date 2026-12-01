"""Aggregate PUBLIC development failures into review-only education objectives."""
import argparse
import json
import re
from .lesson_checkpoint import digest
from .profession_network import identifier, read_json
from .recruitment import load_definitions


def objectives(report, catalog):
    if not isinstance(report, dict) or any(report.get(k) is not False for k in
            ('protected_exam', 'competency_verified', 'promotion_authorized')):
        raise ValueError('only unapproved public development reports are accepted')
    records, professions = load_definitions(catalog)
    name = report.get('profession')
    if not identifier(name) or name not in professions:
        raise ValueError('unknown profession')
    keys = professions[name]
    if report.get('curriculum_sha256') != digest([records[k] for k in keys]):
        raise ValueError('curriculum binding mismatch')
    for field in ('exam_sha256', 'weights_sha256'):
        value = report.get(field)
        if not isinstance(value, str) or not re.fullmatch(r'[0-9a-f]{64}', value):
            raise ValueError('invalid benchmark fingerprint')
    rows = report.get('results')
    if not isinstance(rows, list) or not 1 <= len(rows) <= 200 or type(report.get('total')) is not int or report['total'] != len(rows):
        raise ValueError('invalid benchmark size')
    groups = {g: {'total':0, 'learned':0, 'lexical':0} for g in ('supported','unsupported')}
    stats = {k: {'tested':0, 'abstained':0, 'confused':0} for k in keys}
    unsupported = 0
    seen = set()
    for row in rows:
        if not isinstance(row,dict) or set(row) != {'id','group','expected','learned','lexical','learned_correct','lexical_correct'}:
            raise ValueError('invalid benchmark row')
        if not identifier(row['id']) or row['id'] in seen:
            raise ValueError('invalid or duplicate benchmark case')
        seen.add(row['id'])
        if any(row[k] is not None and (not identifier(row[k]) or row[k] not in keys) for k in ('expected','learned','lexical')):
            raise ValueError('concept outside curriculum')
        target, predicted = row['expected'], row['learned']
        group = 'supported' if target is not None else 'unsupported'
        if row['group'] != group or any(row[m+'_correct'] is not (row[m] == target) for m in ('learned','lexical')):
            raise ValueError('inconsistent benchmark result')
        groups[group]['total'] += 1
        for mode in ('learned','lexical'):
            groups[group][mode] += int(row[mode+'_correct'])
        if target is None:
            unsupported += int(predicted is not None)
        else:
            stats[target]['tested'] += 1
            if predicted is None:
                stats[target]['abstained'] += 1
            elif predicted != target:
                stats[target]['confused'] += 1
    if report.get('groups') != groups or any(type(report.get(m+'_correct')) is not int or report[m+'_correct'] != sum(g[m] for g in groups.values()) for m in ('learned','lexical')):
        raise ValueError('inconsistent benchmark totals')
    # Only aggregate labels and counts leave this function, not question text or case IDs.
    binding = {k:report[k] for k in ('profession','exam_sha256','curriculum_sha256','weights_sha256')}
    tasks = []
    def add(action, concept, counts, source=None):
        task = {**binding, 'action':action, 'concept':concept, 'counts':counts,
                'source_reference':source, 'status':'review_required', 'execution_authorized':False}
        tasks.append(dict(task, objective_id=digest(task)))
    if unsupported:
        add('improve_scope_rejection',None,{'tested':groups['unsupported']['total'],'false_accepts':unsupported})
    for key, counts in sorted(stats.items(), key=lambda item: (-(item[1]['abstained']+item[1]['confused']), item[0])):
        if counts['abstained'] or counts['confused']:
            add('expand_concept_instruction',key,counts,records[key][0]['source'])
    return {**binding,'objectives':tasks,'benchmark_sha256':digest(report),
            'protected_exam':False,'training_authorized':False,'promotion_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report',required=True)
    p.add_argument('--catalog',default='examples/psychology_definitions.json')
    a=p.parse_args()
    print(json.dumps(objectives(read_json(a.report),a.catalog),indent=2))


if __name__=='__main__': main()
