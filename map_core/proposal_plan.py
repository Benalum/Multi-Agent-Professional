"""Preflight collaboration experiments; no inference or production mutation."""
from .config import load_limits
from .evaluation import exam_digest

def plan(proposals,items,registry,*,limits=None):
    settings=load_limits(overrides=limits)
    items=tuple(items)
    if not 1<=len(items)<=1000 or exam_digest(items)==proposals['exam_sha256']:
        raise ValueError('use a separate development evaluation exam')
    candidates=proposals['proposals']
    if len(candidates)>settings['proposal_limit'] or settings['max_calls']<5:
        raise ValueError('proposal or per-question budget insufficient')
    pairs=[]
    for p in candidates:
        names=p['professionals']
        if p['action']!='evaluate_collaboration' or len(names)!=2 or len(set(names))!=2 or any(n not in registry.experts for n in names):
            raise ValueError('invalid professional pair')
        pair=tuple(sorted(names))
        if pair in pairs: raise ValueError('duplicate pair')
        pairs.append(pair)
    # Two individual baselines, repeated generalist, and five-call collaboration.
    calls=len(items)*len(pairs)*(2+settings['max_calls']+5)
    if calls>settings['sweep_total_calls']:
        raise ValueError('experiment exceeds approved call budget')
    return {'pairs':pairs,'evaluation_exam_sha256':exam_digest(items),'discovery_exam_sha256':proposals['exam_sha256'],
            'max_provider_calls':calls,'max_reserved_output_tokens':calls*settings['max_tokens'],
            'limits':settings,'promotion_authorized':False}
