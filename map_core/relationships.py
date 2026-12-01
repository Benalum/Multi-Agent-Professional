"""Read-only relationship candidates from independent exam outcomes."""
from itertools import combinations

def relationship_graph(reports):
    if not reports: raise ValueError('empty reports')
    first=next(iter(reports.values()))
    n=first['total']
    if type(n) is not int or n<1: raise ValueError('invalid exam size')
    sets={}
    for name,r in reports.items():
        if any(r[k]!=first[k] for k in ('exam_sha256','total','scoring','limits','seed_label')):
            raise ValueError('incomparable reports')
        outcomes=r['outcomes']
        if len(outcomes)!=n or any(x not in ('correct','incorrect','abstained','error') for x in outcomes):
            raise ValueError('invalid outcomes')
        sets[name]={i for i,x in enumerate(outcomes) if x=='correct'}
        if len(sets[name])!=r['correct']: raise ValueError('inconsistent correctness')
    edges=[]
    for a,b in combinations(sorted(sets),2):
        x,y=sets[a],sets[b]
        union=len(x|y)
        edges.append({'source':a,'target':b,'complementarity':(union-max(len(x),len(y)))/n,
                      'shared_failure':(n-union)/n,'correctness_jaccard':len(x&y)/union if union else None})
    edges.sort(key=lambda e:(-e['complementarity'],e['source'],e['target']))
    return {'exam_sha256':first['exam_sha256'],'nodes':[{'name':a,'accuracy':len(sets[a])/n} for a in sorted(sets)],
            'edges':edges,'promotion_authorized':False}
