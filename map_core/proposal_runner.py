"""Execute preflighted pair experiments with fixed participants and no promotion."""
from .proposal_plan import plan
from .benchmark import benchmark, repeated
from .collaboration import CollaborativeNetwork
from .synthesis import synthesize

class FixedPair:
    def __init__(self, experts): self.experts=tuple(experts)
    def route(self, question): return self.experts

def run(proposals,items,registry,provider,*,model,limits=None,seed=0):
    items=tuple(items)
    preflight=plan(proposals,items,registry,limits=limits)
    settings=preflight['limits']
    reports=[]
    for names in preflight['pairs']:
        experts=tuple(registry.experts[n] for n in names)
        def individual(expert):
            return lambda p,q,s:p.answer(expert,q,(),s['max_tokens'])
        def collaborate(p,q,s):
            network=CollaborativeNetwork(FixedPair(experts),p,max_calls=4,max_tokens=s['max_tokens'])
            result=synthesize(network,p,q,s['max_tokens'])
            if result.status=='synthesis_failed': raise RuntimeError('synthesis failed')
            return result.answer
        strategies={'first':individual(experts[0]),'second':individual(experts[1]),'repeated':repeated,'collaboration':collaborate}
        result=benchmark(items,provider,strategies,model=model,limits=settings,seed=seed)
        reports.append({'professionals':names,'reports':result})
    calls=sum(r['provider_calls'] for pair in reports for r in pair['reports'].values())
    if calls>preflight['max_provider_calls']: raise RuntimeError('preflight budget violated')
    return {'plan':preflight,'experiments':reports,'provider_calls':calls,'promotion_authorized':False}
