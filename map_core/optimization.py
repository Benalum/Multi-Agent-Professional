"""Exploratory Pareto selection; never changes production."""
import math

def frontier(reports):
    eligible={}
    excluded={}
    for name,r in reports.items():
        if r.get('provider_failures',0) or r.get('errors',0):
            excluded[name]='execution failures'
            continue
        calls=r['provider_calls']
        if not all(r['measured_'+k+'_calls']==calls and type(r['reported_'+k+'_tokens']) is int and r['reported_'+k+'_tokens']>=0 for k in ('input','output')):
            excluded[name]='incomplete token accounting'
            continue
        accuracy=r['accuracy']
        if not isinstance(accuracy,(int,float)) or not math.isfinite(accuracy) or not 0<=accuracy<=1:
            raise ValueError('invalid accuracy')
        eligible[name]=(accuracy,r['reported_input_tokens']+r['reported_output_tokens'])
    keep=[]
    for name,(a,t) in eligible.items():
        if not any(x>=a and y<=t and (x>a or y<t) for other,(x,y) in eligible.items() if other!=name):
            keep.append(name)
    return {'frontier':sorted(keep),'excluded':excluded,'promotion_authorized':False}
