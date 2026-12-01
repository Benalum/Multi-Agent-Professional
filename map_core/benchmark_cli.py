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

def network_strategy(cls):
    def answer(provider,question,settings):
        registry=chemistry_registry()
        registry.register(Expert('mathematics',frozenset({'optimization','equation','calculus','statistics','probability','algebra'})))
        calls=settings['max_calls']
        tokens=settings['max_tokens']
        if calls==1: return single(provider,question,settings)
        return synthesize(cls(registry,provider,calls-1,tokens),provider,question,tokens).answer
    return answer

def strategies():
    return {'single':single,'repeated':repeated,
            'collaborative':network_strategy(CollaborativeNetwork),
            'hybrid':network_strategy(HybridNetwork)}

def main():
    p=argparse.ArgumentParser(description='Local exploratory benchmark; no promotion authority')
    p.add_argument('--model',required=True)
    p.add_argument('--exam',required=True)
    p.add_argument('--config')
    p.add_argument('--port',type=int,default=11434)
    a=p.parse_args()
    settings=load_limits(a.config)
    with Path(a.exam).open('rb') as f:
        raw=f.read(settings['document_bytes']+1)
    if len(raw)>settings['document_bytes']: p.error('exam too large')
    items=[ExamItem(**item) for item in json.loads(raw)]
    if not 1<=len(items)<=1000: p.error('exam must contain 1 to 1000 items')
    provider=OllamaProvider(a.model,a.port,settings['timeout_seconds'],settings['max_context_chars'],settings['response_bytes'])
    print(json.dumps(benchmark(items,provider,strategies(),model=a.model,limits=settings),indent=2))
    return 0

if __name__=='__main__': raise SystemExit(main())
