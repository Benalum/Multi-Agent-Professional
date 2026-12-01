"""Explicit research-only, append-only curriculum comparison; never promote."""
import argparse
import json
from .candidate_cache import get_candidate
from .definition_exam import evaluate
from .lesson_engine import words
from .profession_network import read_json
from .recruitment import load_definitions


def validate_revision(original, revised):
    old, old_roles = load_definitions(original)
    new, new_roles = load_definitions(revised)
    if old_roles != new_roles or old.keys() != new.keys():
        raise ValueError('revision must preserve concept and profession membership')
    changed = []
    for key,(record,phrases) in old.items():
        replacement,extended = new[key]
        if replacement != record or extended[:len(phrases)] != phrases:
            raise ValueError('revision must preserve records and original phrases')
        normalized = [frozenset(words(p)) for p in extended]
        if len(set(normalized)) != len(normalized):
            raise ValueError('duplicate training token sets')
        if len(extended)>len(phrases):
            changed.append(key)
    if not changed:
        raise ValueError('revision adds no instruction')
    return old, new, old_roles, sorted(changed)


def compare(before, after):
    if any(before[k]!=after[k] for k in ('profession','exam_sha256','total')):
        raise ValueError('incomparable evaluations')
    if len(before['results'])!=len(after['results']) or not before['results']:
        raise ValueError('incomparable rows')
    lost, gained = [], []
    for a,b in zip(before['results'],after['results']):
        if any(a[k]!=b[k] for k in ('id','expected','group')):
            raise ValueError('incomparable rows')
        if a['learned_correct'] and not b['learned_correct']:
            lost.append(a['id'])
        if b['learned_correct'] and not a['learned_correct']:
            gained.append(a['id'])
    return {'exam_sha256':before['exam_sha256'],'total':before['total'],
            'baseline_correct':before['learned_correct'],'candidate_correct':after['learned_correct'],
            'lost':lost,'gained':gained,
            'candidate_false_accepts':after['groups']['unsupported']['total']-after['groups']['unsupported']['learned']}


def experiment(original, revised, profession, cache, regression, challenge):
    old,new,roles,changed = validate_revision(original,revised)
    if profession not in roles:
        raise ValueError('unknown profession')
    # Neither exam is supplied to the trainer. Reject exact token overlap before training.
    exams = [read_json(p) for p in (regression,challenge)]
    sets = []
    for cases in exams:
        if not isinstance(cases,list) or not 1<=len(cases)<=200:
            raise ValueError('invalid exam size')
        if any(not isinstance(c,dict) or not isinstance(c.get('question'),str) or not 1<=len(c['question'])<=2000 for c in cases):
            raise ValueError('invalid exam question')
        sets.append({frozenset(words(c['question'])) for c in cases})
    training = {frozenset(words(p)) for key in roles[profession] for p in new[key][1]}
    if sets[0]&sets[1] or any(s&training for s in sets):
        raise ValueError('exam token-set overlap')
    baseline, base_path, _ = get_candidate(cache,profession,old,roles[profession],restore_only=True)
    candidate, candidate_path, origin = get_candidate(cache,profession,new,roles[profession])
    comparisons = {}
    for name,exam in (('regression',regression),('challenge',challenge)):
        comparisons[name]=compare(evaluate(original,profession,cache,exam),evaluate(revised,profession,cache,exam))
    # Research screening only; public tests cannot certify competency.
    acceptable = all(not c['lost'] and not c['candidate_false_accepts'] for c in comparisons.values()) and bool(comparisons['challenge']['gained'])
    return {'profession':profession,'changed_concepts':[k for k in changed if k in roles[profession]],'baseline_checkpoint':str(base_path),
            'candidate_checkpoint':str(candidate_path),'candidate_origin':origin,
            'baseline_parameters':sum(map(len,baseline.weights)), 'candidate_parameters':sum(map(len,candidate.weights)),
            'comparisons':comparisons,'status':'further_review_required' if acceptable else 'retain_baseline_for_research',
            'protected_exam':False,'competency_verified':False,'promotion_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--original',default='examples/psychology_definitions.json')
    p.add_argument('--revised',default='examples/psychology_definitions_v2.json')
    p.add_argument('--regression',default='examples/definition_development_exam.json')
    p.add_argument('--challenge',default='examples/definition_revision_challenge.json')
    p.add_argument('--cache',default='local_runs/candidates')
    p.add_argument('--profession',required=True)
    a=p.parse_args()
    print(json.dumps(experiment(a.original,a.revised,a.profession,a.cache,a.regression,a.challenge),indent=2))


if __name__=='__main__': main()
