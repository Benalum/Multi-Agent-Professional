"""Deterministic exact-answer evaluation; no training or promotion authority."""
from dataclasses import dataclass, asdict
import hashlib
import json
import time
import unicodedata
from .config import load_limits

@dataclass(frozen=True)
class ExamItem:
    identifier: str
    question: str
    expected: str

def normalize(text):
    return ' '.join(unicodedata.normalize('NFKC',text).casefold().split())

def exam_digest(items):
    return hashlib.sha256(json.dumps([asdict(i) for i in items],sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def evaluate(items, answer, *, model, mode, limits=None, seed=0, capture_answers=False):
    items=tuple(items)
    if not items or len({i.identifier for i in items})!=len(items):
        raise ValueError('empty exam or duplicate identifiers')
    if any(not all(isinstance(v,str) and v.strip() for v in (i.identifier,i.question,i.expected)) for i in items):
        raise ValueError('invalid exam item')
    if type(seed) is not int or not isinstance(model,str) or not model.strip() or not isinstance(mode,str) or not mode.strip():
        raise ValueError('invalid run metadata')
    effective=load_limits(overrides=limits)
    correct=abstained=errors=0
    outcomes=[]
    answers=[]
    start=time.monotonic()
    for item in items:
        outcome='incorrect'
        response=None
        try:
            # Never pass expected answers or identifiers to the candidate.
            response=answer(item.question)
            if response is None or isinstance(response,str) and not response.strip():
                abstained+=1
                outcome='abstained'
            elif not isinstance(response,str):
                errors+=1
                outcome='error'
            elif normalize(response)==normalize(item.expected):
                correct+=1
                outcome='correct'
        except Exception:
            errors+=1
            outcome='error'
        outcomes.append(outcome)
        if capture_answers:
            answers.append({'identifier':item.identifier,'answer':response if isinstance(response,str) else None,'outcome':outcome})
    report={'exam_sha256':exam_digest(items),'model':model,'mode':mode,'limits':effective,
            'seed_label':seed,'total':len(items),'correct':correct,'abstained':abstained,'errors':errors,
            'outcomes':outcomes,'accuracy':correct/len(items),'coverage':(len(items)-abstained-errors)/len(items),
            'elapsed_seconds':time.monotonic()-start,'scoring':'normalized_exact_match'}

    if capture_answers: report['answers']=answers
    return report

def compare(baseline,candidate):
    for key in ('exam_sha256','scoring','total','limits','seed_label'):
        if baseline[key]!=candidate[key]: raise ValueError('incomparable runs: '+key)
    return {'accuracy_delta':candidate['accuracy']-baseline['accuracy'],
            'coverage_delta':candidate['coverage']-baseline['coverage'],
            'elapsed_delta':candidate['elapsed_seconds']-baseline['elapsed_seconds'],
            'promotion_authorized':False}
