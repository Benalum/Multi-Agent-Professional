"""Local, explicit benchmark execution with externally supplied exam JSON."""
import argparse
import json
from pathlib import Path
from . import Expert
from .benchmark import benchmark,single,repeated
from .chemistry import chemistry_registry
from .collaboration import CollaborativeNetwork
from .hybrids import HybridNetwork
from .synthesis import synthesize
from .evaluation import ExamItem
from .config import load_limits
from .ollama import OllamaProvider
from .statistics import paired
from .optimization import frontier
from .adaptive import choose

def network_strategy(cls):
    def answer(provider,question,settings):
        registry=chemistry_registry()
        registry.register(Expert('mathematics',frozenset({'optimization','equation','calculus','statistics','probability','algebra'})))
        calls=settings['max_calls']
        tokens=settings['max_tokens']
        if calls==1: return single(provider,question,settings)
        return synthesize(cls(registry,provider,calls-1,tokens),provider,question,tokens).answer
    return answer

def adaptive(provider,question,settings):
    names=tuple(chemistry_registry().experts)+('mathematics',)
    if choose(question,names,settings['max_calls'])=='hybrid':
        return network_strategy(HybridNetwork)(provider,question,settings)
    return single(provider,question,settings)

def strategies(modes=None):
    available={'single':single,'repeated':repeated,
               'collaborative':network_strategy(CollaborativeNetwork),
               'hybrid':network_strategy(HybridNetwork),'adaptive':adaptive}
    if modes is None:
        modes=('single','repeated','collaborative','hybrid')
    return {name:available[name] for name in modes}

def summarize(reports):
    comparisons={}
    for baseline in ('single','repeated'):
        for candidate in ('collaborative','hybrid','adaptive'):
            if baseline not in reports or candidate not in reports: continue
            a,b=reports[baseline],reports[candidate]
            result=paired(a,b)
            result['provider_call_delta']=b['provider_calls']-a['provider_calls']
            result['elapsed_delta']=b['elapsed_seconds']-a['elapsed_seconds']
            for kind in ('input','output'):
                key='reported_'+kind+'_tokens'
                measured='measured_'+kind+'_calls'
                result[kind+'_token_delta']=(b[key]-a[key] if a[key] is not None and b[key] is not None and a[measured]==a['provider_calls'] and b[measured]==b['provider_calls'] else None)
            comparisons[baseline+'__'+candidate]=result
    # Bonferroni correction across the selected comparison family.
    for result in comparisons.values():
        result['adjusted_p']=min(1.0,len(comparisons)*result['mcnemar_exact_p'])
    return {'reports':reports,'comparisons':comparisons,'optimization':frontier(reports),'promotion_authorized':False}

def main():
    p=argparse.ArgumentParser(description='Local exploratory benchmark; no promotion authority')
    p.add_argument('--model',required=True)
    p.add_argument('--exam',required=True)
    p.add_argument('--config')
    p.add_argument('--port',type=int,default=11434)
    p.add_argument('--capture-answers',action='store_true',help='Include final model answers in private local development report')
    p.add_argument('--modes',nargs='+',choices=('single','repeated','collaborative','hybrid','adaptive'),default=None)
    a=p.parse_args()
    if a.modes and len(set(a.modes))!=len(a.modes): p.error('duplicate modes')
    settings=load_limits(a.config)
    with Path(a.exam).open('rb') as f:
        raw=f.read(settings['document_bytes']+1)
    if len(raw)>settings['document_bytes']: p.error('exam too large')
    items=[ExamItem(**item) for item in json.loads(raw)]
    if not 1<=len(items)<=1000: p.error('exam must contain 1 to 1000 items')
    provider=OllamaProvider(a.model,a.port,settings['timeout_seconds'],settings['max_context_chars'],settings['response_bytes'])
    print(json.dumps(summarize(benchmark(items,provider,strategies(a.modes),model=a.model,limits=settings,capture_answers=a.capture_answers)),indent=2))
    return 0

if __name__=='__main__': raise SystemExit(main())
