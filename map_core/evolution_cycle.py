"""One bounded research cycle; no production mutation."""
from .config import load_limits
from .evaluation import normalize, exam_digest
from .overlap import profile
from .relationships import relationship_graph
from .proposals import propose
from .proposal_runner import run
from .proposal_review import review

def cycle(discovery,evaluation,registry,provider,*,model,limits=None):
    settings=load_limits(overrides=limits)
    discovery,evaluation=tuple(discovery),tuple(evaluation)
    experts=tuple(registry.experts.values())
    for items in (discovery,evaluation):
        if not 1<=len(items)<=1000 or len({i.identifier for i in items})!=len(items):
            raise ValueError('invalid exam dimensions')
        if any(not all(isinstance(v,str) and v.strip() for v in (i.identifier,i.question,i.expected)) for i in items):
            raise ValueError('invalid exam item')
    if {normalize(i.question) for i in discovery}&{normalize(i.question) for i in evaluation}:
        raise ValueError('overlapping exam questions')
    if not 1<=len(experts)<=32 or settings['max_calls']<5:
        raise ValueError('invalid cycle dimensions')
    discovery_calls=len(discovery)*len(experts)
    possible_pairs=min(settings['proposal_limit'],len(experts)*(len(experts)-1)//2)
    bound=discovery_calls+len(evaluation)*possible_pairs*(7+settings['max_calls'])
    if bound>settings['sweep_total_calls']:
        raise ValueError('cycle exceeds total budget')
    observed=profile(discovery,provider,experts,model=model,limits=settings)
    if any(r['errors'] for r in observed['reports'].values()):
        return {'status':'discovery_failed','provider_calls':discovery_calls,'max_provider_calls':bound,
                'failed_experts':[name for name,r in observed['reports'].items() if r['errors']], 'promotion_authorized':False}
    graph=relationship_graph(observed['reports'])
    proposals=propose(graph,limits=settings)
    remaining=dict(settings,sweep_total_calls=settings['sweep_total_calls']-discovery_calls)
    if not proposals['proposals']:
        return {'status':'no_candidates','discovery_exam_sha256':exam_digest(discovery),'max_provider_calls':bound,'provider_calls':discovery_calls,'promotion_authorized':False}
    executed=run(proposals,evaluation,registry,provider,model=model,limits=remaining)
    return {'status':'reviewed','max_provider_calls':bound,'provider_calls':discovery_calls+executed['provider_calls'],
            'proposals':proposals,'execution':executed,'review':review(executed),'promotion_authorized':False}
