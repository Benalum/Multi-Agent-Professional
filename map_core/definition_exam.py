"""Public development benchmark of cached definition selectors versus lexical retrieval."""
import argparse
import json
from .candidate_cache import get_candidate
from .lesson_checkpoint import digest
from .lesson_engine import words
from .profession_network import identifier, read_json
from .recruitment import load_definitions, candidate_answer


def lexical(student, question):
    """Nearest training phrase by Jaccard overlap, with fixed abstention rules."""
    query = words(question)
    scores = {}
    for key, lesson in student.lessons.items():
        scores[key] = max((len(query & words(p))/len(query | words(p))
                           for p in lesson['phrases'] if len(query & words(p)) >= 2), default=0)
    best = max(scores, key=scores.get)
    if scores[best] < .25 or sum(s == scores[best] for s in scores.values()) != 1:
        return None
    return best


def evaluate(catalog, profession, root, exam):
    records, professions = load_definitions(catalog)
    if not identifier(profession) or profession not in professions:
        raise ValueError('unknown definition profession')
    keys = professions[profession]
    student, _, _ = get_candidate(root, profession, records, keys, restore_only=True)
    cases = read_json(exam)
    if not isinstance(cases, list) or not 1 <= len(cases) <= 200:
        raise ValueError('invalid exam size')
    seen, questions = set(), set()
    training = {frozenset(words(p)) for key in keys for p in records[key][1]}
    rows = []
    for case in cases:
        if not isinstance(case, dict) or set(case) != {'id','question','expected'}:
            raise ValueError('invalid exam case')
        ident, question, expected = (case[k] for k in ('id','question','expected'))
        if not identifier(ident) or ident in seen or not isinstance(question,str) or not 1<=len(question.strip())<=2000:
            raise ValueError('invalid exam identity or question')
        tokens = frozenset(words(question))
        if not tokens or tokens in questions or tokens in training:
            raise ValueError('duplicate or training token-set overlap')
        if expected is not None and (not identifier(expected) or expected not in records):
            raise ValueError('unknown expected concept')
        seen.add(ident)
        questions.add(tokens)
        target = expected if expected in keys else None
        result = candidate_answer(student, records, question)
        predicted = result.get('concept')
        baseline = lexical(student, question)
        rows.append({'id':ident,'group':'supported' if target else 'unsupported',
                     'expected':target,'learned':predicted,'lexical':baseline,
                     'learned_correct':predicted==target,'lexical_correct':baseline==target})
    groups = {}
    for group in ('supported','unsupported'):
        subset = [r for r in rows if r['group']==group]
        groups[group] = {'total':len(subset), **{m:sum(r[m+'_correct'] for r in subset) for m in ('learned','lexical')}}
    return {'profession':profession,'exam_sha256':digest(cases),'curriculum_sha256':digest([records[k] for k in keys]),
            'weights_sha256':digest(student.weights),'baseline':'nearest_phrase_jaccard_min_two_words_score_0.25_unique',
            'groups':groups,'total':len(rows),'learned_correct':sum(r['learned_correct'] for r in rows),
            'lexical_correct':sum(r['lexical_correct'] for r in rows),'results':rows,
            'protected_exam':False,'competency_verified':False,'promotion_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--catalog',default='examples/psychology_definitions.json')
    p.add_argument('--exam',default='examples/definition_development_exam.json')
    p.add_argument('--cache',default='local_runs/candidates')
    p.add_argument('--profession',required=True)
    a=p.parse_args()
    print(json.dumps(evaluate(a.catalog,a.profession,a.cache,a.exam),indent=2))


if __name__=='__main__': main()
