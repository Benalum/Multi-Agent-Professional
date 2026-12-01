"""Compare two local lesson checkpoints on the same frozen development cases."""
import argparse
import json
import math
from pathlib import Path
from .lesson_checkpoint import digest, restore
from .lesson_engine import number


def normalize(text):
    return ' '.join(text.casefold().split())


def read_cases(path):
    with Path(path).open('rb') as f:
        raw = f.read(65537)
    if len(raw) > 65536:
        raise ValueError('exam too large')
    cases = json.loads(raw)
    if not isinstance(cases, list) or not 1 <= len(cases) <= 200:
        raise ValueError('invalid exam size')
    seen = set()
    questions = set()
    for case in cases:
        if not isinstance(case, dict) or set(case) != {'id','question','values','expected'}:
            raise ValueError('invalid case schema')
        ident, question, values, expected = (case[k] for k in ('id','question','values','expected'))
        if not isinstance(ident,str) or not ident.strip() or ident in seen:
            raise ValueError('invalid or duplicate case id')
        if not isinstance(question,str) or not 1 <= len(question.strip()) <= 2000 or normalize(question) in questions:
            raise ValueError('invalid or duplicate question')
        if not isinstance(values,dict) or len(values)>12:
            raise ValueError('invalid quantities')
        for value in values.values(): number(value)
        if expected is not None:
            if not isinstance(expected,dict) or set(expected)!={'concept','value','unit'}:
                raise ValueError('invalid expected answer')
            if any(not isinstance(expected[k],str) or not expected[k].strip() for k in ('concept','unit')):
                raise ValueError('invalid expected metadata')
            number(expected['value'])
        seen.add(ident)
        questions.add(normalize(question))
    return cases


def compare(baseline, candidate, cases):
    training = {normalize(p) for student in (baseline,candidate)
                for lesson in student.lessons.values() for p in lesson['phrases']}
    if any(normalize(c['question']) in training for c in cases):
        raise ValueError('exact training phrase overlap')
    rows = []
    for case in cases:
        expected = case['expected']
        group = ('unsupported' if expected is None else 'retention' if expected['concept'] in baseline.lessons else 'new')
        row = {'id':case['id'],'group':group}
        for name,student in (('baseline',baseline),('candidate',candidate)):
            result = student.answer(case['question'],dict(case['values']))
            correct = (result.get('status')=='abstain' if expected is None else
                       result.get('status')=='solved' and result.get('concept')==expected['concept'] and
                       result.get('unit')==expected['unit'] and
                       math.isclose(result['value'],expected['value'],rel_tol=1e-8,abs_tol=1e-9))
            row[name] = {'correct':correct,'status':result['status'],'concept':result.get('concept'),'value':result.get('value')}
        rows.append(row)
    groups = {}
    for name in ('retention','new','unsupported'):
        subset = [row for row in rows if row['group']==name]
        groups[name] = {'total':len(subset), **{m:sum(row[m]['correct'] for row in subset) for m in ('baseline','candidate')}}
    lost = [row['id'] for row in rows if row['baseline']['correct'] and not row['candidate']['correct']]
    return {'exam_sha256':digest(cases),'groups':groups,'lost_previously_correct':lost,
            'newly_correct':[row['id'] for row in rows if not row['baseline']['correct'] and row['candidate']['correct']],
            'results':rows,'promotion_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ('baseline-lessons','baseline-checkpoint','candidate-lessons','candidate-checkpoint','exam'):
        p.add_argument('--'+flag,required=True)
    a=p.parse_args()
    cases=read_cases(a.exam)
    baseline=restore(a.baseline_lessons,a.baseline_checkpoint)
    candidate=restore(a.candidate_lessons,a.candidate_checkpoint)
    print(json.dumps(compare(baseline,candidate,cases),indent=2))


if __name__=='__main__': main()
