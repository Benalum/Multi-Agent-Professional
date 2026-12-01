"""Bounded exploratory budget sweeps, not production optimization."""
from .config import load_limits
from .benchmark import benchmark
from .benchmark_cli import strategies,summarize

def plan_sweep(question_count,call_limits,*,limits=None,max_total_calls=None):
    settings=load_limits(overrides=limits)
    if max_total_calls is None: max_total_calls=settings['sweep_total_calls']
    if type(question_count) is not int or not 1<=question_count<=1000:
        raise ValueError('invalid question count')
    if type(max_total_calls) is not int or not 1<=max_total_calls<=1000000:
        raise ValueError('invalid sweep budget')
    if not isinstance(call_limits,(list,tuple)) or not 1<=len(call_limits)<=settings['sweep_configurations']:
        raise ValueError('invalid sweep size')
    configs=[load_limits(overrides={**settings,'max_calls':n}) for n in call_limits]
    if len(set(call_limits))!=len(call_limits): raise ValueError('duplicate configuration')
    bound=question_count*sum(1+3*c['max_calls'] for c in configs)
    if bound>max_total_calls: raise ValueError('sweep exceeds approved call budget')
    return {'configs':configs,'max_provider_calls':bound,
            'max_reserved_output_tokens':bound*settings['max_tokens']}

def run_sweep(items,provider,call_limits,*,model,limits=None,max_total_calls=None):
    items=tuple(items)
    plan=plan_sweep(len(items),call_limits,limits=limits,max_total_calls=max_total_calls)
    runs=[]
    for settings in plan['configs']:
        reports=benchmark(items,provider,strategies(),model=model,limits=settings)
        runs.append({'max_calls':settings['max_calls'],'result':summarize(reports)})
    return {'plan':plan,'runs':runs,'promotion_authorized':False}
