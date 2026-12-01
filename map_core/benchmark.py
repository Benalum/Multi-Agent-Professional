"""Paired exact-match comparison with observed call and token reservations."""
from collections import Counter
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
        self.input_tokens=0
        self.output_tokens=0
        self.measured_inputs=0
        self.measured_outputs=0
        self.failures=Counter()
    def answer(self,expert,question,peer_notes,max_tokens):
        if type(max_tokens) is not int or not 1<=max_tokens<=self.tokens or self.remaining<=0:
            raise ValueError('benchmark budget exhausted')
        self.remaining-=1
        self.calls+=1
        self.reserved+=max_tokens
        try:
            response=self.provider.answer(expert,question,peer_notes,max_tokens)
            if not isinstance(response,str) or not response.strip():
                raise ValueError('invalid provider answer')
        except Exception as exc:
            self.failures[type(exc).__name__]+=1
            raise
        usage=getattr(self.provider,'last_usage',None)
        if isinstance(usage,dict):
            for key, counter, measured in [('input_tokens','input_tokens','measured_inputs'),('output_tokens','output_tokens','measured_outputs')]:
                value=usage.get(key)
                if type(value) is int and value>=0:
                    setattr(self,counter,getattr(self,counter)+value)
                    setattr(self,measured,getattr(self,measured)+1)
        return response

def benchmark(items,provider,strategies,*,model,limits=None,seed=0,capture_answers=False):
    items=tuple(items)
    settings=load_limits(overrides=limits)
    reports={}
    for name,strategy in strategies.items():
        calls=reserved=0
        failures=Counter()
        inputs=outputs=measured_inputs=measured_outputs=0
        def answer(question):
            nonlocal calls,reserved,inputs,outputs,measured_inputs,measured_outputs
            bounded=BudgetProvider(provider,settings['max_calls'],settings['max_tokens'])
            try: return strategy(bounded,question,settings)
            finally:
                failures.update(bounded.failures)
                calls+=bounded.calls
                reserved+=bounded.reserved
                inputs+=bounded.input_tokens
                outputs+=bounded.output_tokens
                measured_inputs+=bounded.measured_inputs
                measured_outputs+=bounded.measured_outputs
        report=evaluate(items,answer,model=model,mode=name,limits=settings,seed=seed,capture_answers=capture_answers)
        report.update(provider_calls=calls,reserved_output_tokens=reserved,
                      provider_failures=sum(failures.values()),provider_failure_types=dict(failures))
        report.update(reported_input_tokens=inputs if measured_inputs else None,
                      reported_output_tokens=outputs if measured_outputs else None,
                      measured_input_calls=measured_inputs,measured_output_calls=measured_outputs)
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
