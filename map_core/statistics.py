"""Paired exploratory statistics; no promotion authority."""
import math
import random
from .evaluation import compare

def paired(baseline,candidate,*,resamples=2000,seed=0):
    compare(baseline,candidate)
    if type(resamples) is not int or not 100<=resamples<=10000: raise ValueError('invalid resamples')
    a,b=baseline['outcomes'],candidate['outcomes']
    n=baseline['total']
    valid={'correct','incorrect','abstained','error'}
    if not 1<=n<=1000 or len(a)!=n or len(b)!=n or any(x not in valid for x in a+b):
        raise ValueError('invalid paired outcomes')
    if sum(x=='correct' for x in a)!=baseline['correct'] or sum(x=='correct' for x in b)!=candidate['correct']:
        raise ValueError('inconsistent counts')
    gains=sum(x!='correct' and y=='correct' for x,y in zip(a,b))
    losses=sum(x=='correct' and y!='correct' for x,y in zip(a,b))
    both_wrong=sum(x!='correct' and y!='correct' for x,y in zip(a,b))
    d=gains+losses
    p=min(1.0,2*sum(math.comb(d,k) for k in range(min(gains,losses)+1))/2**d) if d else 1.0
    rng=random.Random(seed)
    # Multinomial bootstrap of paired differences, via categorical draws.
    samples=sorted(sum(1 if (u:=rng.random())<gains/n else -1 if u<d/n else 0 for _ in range(n))/n for _ in range(resamples))
    return {'accuracy_delta':(gains-losses)/n,'gains':gains,'losses':losses,
            'both_not_correct':both_wrong,'mcnemar_exact_p':p,
            'bootstrap_95_interval':[samples[int(.025*(resamples-1))],samples[int(.975*(resamples-1))]],
            'resamples':resamples,'bootstrap_seed':seed,'promotion_authorized':False}
