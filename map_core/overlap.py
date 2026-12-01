"""Measure complementary correctness, not latent knowledge."""
from itertools import combinations
from .evaluation import evaluate
from .config import load_limits

def profile(items,provider,experts,*,model,limits=None):
    items=tuple(items)
    experts=tuple(experts)
    settings=load_limits(overrides=limits)
    if not 1<=len(items)<=1000 or not 1<=len(experts)<=32 or len({e.name for e in experts})!=len(experts):
        raise ValueError('invalid experiment dimensions')
    if len(items)*len(experts)>settings['sweep_total_calls']:
        raise ValueError('experiment exceeds call budget')
    reports={}
    for expert in experts:
        reports[expert.name]=evaluate(items,lambda q:provider.answer(expert,q,(),settings['max_tokens']),model=model,mode=expert.name,limits=settings)
    pairs=[]
    for a,b in combinations(reports,2):
        x,y=reports[a]['outcomes'],reports[b]['outcomes']
        both=sum(i=='correct' and j=='correct' for i,j in zip(x,y))
        only_a=sum(i=='correct' and j!='correct' for i,j in zip(x,y))
        only_b=sum(i!='correct' and j=='correct' for i,j in zip(x,y))
        pairs.append({'experts':[a,b],'both_correct':both,'only_first_correct':only_a,'only_second_correct':only_b,'neither_correct':len(items)-both-only_a-only_b,'oracle_accuracy':(both+only_a+only_b)/len(items)})
    oracle=sum(any(r['outcomes'][i]=='correct' for r in reports.values()) for i in range(len(items)))/len(items)
    return {'reports':reports,'pairs':pairs,'oracle_accuracy':oracle,'promotion_authorized':False}
