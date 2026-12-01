"""Paired exact-match comparison with observed call and token reservations."""
from .evaluation import evaluate, normalize
from .config import load_limits
from . import Expert

class BudgetProvider:
    def __init__(self,provider,calls,tokens):
        self.provider=provider
        self.remaining=calls
        self.tokens=tokens
        self.calls=0
        self.reserved=0
    def answer(self,expert,question,peer_notes,max_tokens):
        if type(max_tokens) is not int or not 1<=max_tokens<=self.tokens or self.remaining<=0:
            raise ValueError('benchmark budget exhausted')
        self.remaining-=1
        self.calls+=1
        self.reserved+=max_tokens
        return self.provider.answer(expert,question,peer_notes,max_tokens)

def benchmark(items,provider,strategies,*,model,limits=None,seed=0):
    items=tuple(items)
    settings=load_limits(overrides=limits)
    reports={}
    for name,strategy in strategies.items():
        calls=reserved=0
        def answer(question):
            nonlocal calls,reserved
            bounded=BudgetProvider(provider,settings['max_calls'],settings['max_tokens'])
            try: return strategy(bounded,question,settings)
            finally:
                calls+=bounded.calls
                reserved+=bounded.reserved
        report=evaluate(items,answer,model=model,mode=name,limits=settings,seed=seed)
        report.update(provider_calls=calls,reserved_output_tokens=reserved)
        reports[name]=report
    return reports

def single(provider,question,settings):
    return provider.answer(Expert('generalist',frozenset({'general'})),question,(),settings['max_tokens'])

def repeated(provider,question,settings):
    from collections import Counter
    answers=[]
    for _ in range(settings['max_calls']):
        response=single(provider,question,settings)
        if isinstance(response,str) and response.strip(): answers.append(normalize(response))
    if not answers: return None
    counts=Counter(answers).most_common()
    return counts[0][0] if len(counts)==1 or counts[0][1]>counts[1][1] else None
