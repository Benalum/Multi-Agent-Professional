"""Public numerical competency audit; compares a learned selector with field-only rules."""
import math
from .lesson_engine import words, number, expression
from .lesson_exam import read_cases
from .lesson_checkpoint import digest


def rule_answer(student, values):
    matches = [lesson for lesson in student.lessons.values() if set(lesson['fields']) == set(values)]
    valid = []
    for lesson in matches:
        try:
            if any(not bounds[0]<=number(values[k])<=bounds[1] for k,bounds in lesson['fields'].items()):
                continue
            value = expression(lesson['expression'],values)
        except ValueError:
            continue
        valid.append({'status':'solved','concept':lesson['id'],'value':value,'unit':lesson['unit']})
    return valid[0] if len(valid)==1 else {'status':'abstain'}


def audit(student, exam):
    cases=read_cases(exam)
    training={frozenset(words(p)) for lesson in student.lessons.values() for p in lesson['phrases']}
    seen=set()
    groups={'supported':{'total':0,'learned':0,'rules':0},'unsupported':{'total':0,'learned':0,'rules':0}}
    counts={key:{'tested':0,'failed':0} for key in student.ids}
    rows=[]
    for case in cases:
        tokens=frozenset(words(case['question']))
        if not tokens or tokens in training or tokens in seen:
            raise ValueError('exam token-set overlap')
        seen.add(tokens)
        expected=case['expected']
        if expected is not None and expected['concept'] not in counts:
            raise ValueError('exam concept outside curriculum')
        group='supported' if expected is not None else 'unsupported'
        outcomes={}
        for name,result in [('learned',student.answer(case['question'],case['values'])),('rules',rule_answer(student,case['values']))]:
            correct=(result['status']=='abstain' if expected is None else
                     result['status']=='solved' and result['concept']==expected['concept'] and
                     result['unit']==expected['unit'] and math.isclose(result['value'],expected['value'],rel_tol=1e-8,abs_tol=1e-9))
            outcomes[name]=correct
            groups[group][name]+=int(correct)
        groups[group]['total']+=1
        if expected is not None:
            counts[expected['concept']]['tested']+=1
            counts[expected['concept']]['failed']+=int(not outcomes['learned'])
        rows.append({'id':case['id'],'group':group,**outcomes})
    missing=[k for k,v in counts.items() if not v['tested']]
    weaknesses=[k for k,v in counts.items() if v['failed']]
    false_accepts=groups['unsupported']['total']-groups['unsupported']['learned']
    return {'exam_sha256':digest(cases),'weights_sha256':digest(student.weights),
            'curriculum_sha256':digest(list(student.lessons.values())),
            'groups':groups,'concepts':counts,'missing_coverage':missing,'weaknesses':weaknesses,
            'false_accepts':false_accepts,'results':rows,
            'status':'education_required' if weaknesses or false_accepts or missing or not groups['unsupported']['total'] else 'further_review_required',
            'protected_exam':False,'competency_verified':False,'promotion_authorized':False}
