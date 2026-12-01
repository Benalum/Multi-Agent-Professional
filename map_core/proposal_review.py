"""Exploratory evidence review, never a production approval."""
from .statistics import paired

def review(run, *, minimum_gain=.05, alpha=.05):
    if not 0 < minimum_gain <= 1 or not 0 < alpha < 1:
        raise ValueError('invalid review thresholds')
    experiments=run['experiments']
    comparisons=3*len(experiments)
    results=[]
    for experiment in experiments:
        reports=experiment['reports']
        candidate=reports['collaboration']
        evidence={}
        for name in ('first','second','repeated'):
            baseline=reports[name]
            if baseline['model']!=candidate['model']:
                raise ValueError('different model labels')
            stats=paired(baseline,candidate)
            stats['adjusted_p']=min(1,stats['mcnemar_exact_p']*comparisons)
            stats['call_delta']=candidate['provider_calls']-baseline['provider_calls']
            evidence[name]=stats
        failed_modes=[name for name,report in reports.items() if report['errors'] or report.get('provider_failures',0)]
        passed=not failed_modes and all(e['accuracy_delta']>=minimum_gain and e['adjusted_p']<=alpha and e['bootstrap_95_interval'][0]>0 for e in evidence.values())
        results.append({'professionals':experiment['professionals'],'comparisons':evidence,
                        'failed_modes':failed_modes,'status':'invalid_experiment' if failed_modes else 'replication_candidate' if passed else 'insufficient_evidence'})
    return {'results':results,'minimum_gain':minimum_gain,'alpha':alpha,'promotion_authorized':False}
