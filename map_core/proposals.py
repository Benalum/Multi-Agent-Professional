"""Generate bounded collaboration experiments without modifying the network."""
import math

def propose(graph, *, limit=3, minimum_gain=.05):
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
    return {'exam_sha256':graph['exam_sha256'],'proposals':candidates[:limit],'promotion_authorized':False}
