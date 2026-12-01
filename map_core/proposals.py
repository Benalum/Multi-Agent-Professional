"""Generate bounded collaboration experiments without modifying the network."""
import math
from .config import load_limits

def propose(graph, *, limit=None, minimum_gain=None, limits=None):
    settings=load_limits(overrides=limits)
    if limit is None: limit=settings['proposal_limit']
    if minimum_gain is None: minimum_gain=settings['proposal_gain_basis_points']/10000
    if type(limit) is not int or not 1 <= limit <= 32:
        raise ValueError('invalid proposal limit')
    if not math.isfinite(minimum_gain) or not 0 < minimum_gain <= 1:
        raise ValueError('invalid minimum gain')
    candidates=[]
    for edge in graph['edges']:
        gain=edge['complementarity']
        if not math.isfinite(gain) or not 0 <= gain <= 1:
            raise ValueError('invalid complementarity')
        if gain >= minimum_gain:
            candidates.append({'professionals':[edge['source'],edge['target']], 'oracle_gain':gain,'action':'evaluate_collaboration'})
    candidates.sort(key=lambda x:(-x['oracle_gain'],x['professionals']))
    return {'exam_sha256':graph['exam_sha256'],'proposals':candidates[:limit],'effective_limit':limit,'effective_minimum_gain':minimum_gain,'promotion_authorized':False}
