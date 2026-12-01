"""End-to-end local application acceptance, not scientific certification."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from .lesson_checkpoint import digest
from .profession_network import read_json


def run(output, *, discover=False, runner=subprocess.run, test_gate=True):
    root=Path(output)
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    directory=Path(tempfile.mkdtemp(prefix='acceptance-',dir=root))
    state=directory/'workspace'
    report={'directory':str(directory),'checks':{},'competency_verified':False,
            'training_authorized':False,'promotion_authorized':False}

    def finish(status):
        report['status']=status
        (directory/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        return report

    def call(name,args,timeout=60):
        path=directory/(name+'.log')
        with path.open('x',encoding='utf-8') as log:
            result=runner([sys.executable,*args],stdout=log,stderr=subprocess.STDOUT,timeout=timeout,check=False)
        if result.returncode!=0:
            raise ValueError('command failed: '+name)
        return path

    def app(name,*args,expanded=False):
        command=['-m','map_core.local_app','--root',str(state)]
        if expanded:
            command.extend(['--catalog','examples/expanded_definitions.json'])
        path=call(name,[*command,*args])
        # Combined cycle reports can exceed the configuration-file limit.
        with path.open('rb') as f:
            data=f.read(2_000_001)
        if len(data)>2_000_000:
            raise ValueError('acceptance output exceeds budget')
        value=json.loads(data)
        if not isinstance(value,dict) or value.get('promotion_authorized') is not False:
            raise ValueError('unexpected application report')
        return value

    def check(name, passed):
        report['checks'][name]=bool(passed)
        if not passed:
            raise ValueError('acceptance check failed: '+name)

    try:
        if test_gate:
            call('tests',['-m','unittest','discover','-s','tests','-v'],180)
            check('software_tests',True)
        q='Find density from sample mass and volume'
        quantities='{"mass_g":81,"volume_ml":30}'
        a=app('density','ask',q,'--values',quantities)
        b=app('density_restart','ask',q,'--values',quantities)
        check('numeric_answer',a['answer']['value']==2.7 and a['answer']['unit']=='g/mL')
        check('numeric_restart',a['numerical_models']['chemistry']['origin']=='trained' and b['numerical_models']['chemistry']['origin']=='restored' and a['answer']==b['answer'])
        c=app('recruit','ask','How does classical conditioning associate stimuli?')
        check('on_demand_psychology',c['answer']['concept']=='classical_conditioning' and set(c['recruitment']['candidates'])=={'psychology','behavioral_psychology'})
        baseline=Path(c['recruitment']['candidates']['psychology']['checkpoint'])
        baseline_digest=digest(read_json(baseline))
        n=app('missing','ask','Explain neuroscience and synaptic transmission')
        check('missing_specialty',n['status']=='research_required' and n['answer'] is None and 'neuroscience' in n['missing_answers'])
        check('parent_reuse',n['recruitment']['candidates']['psychology']['origin']=='restored')
        unknown=app('unknown','ask','Who wrote Hamlet?')
        check('unknown_abstention',unknown['status']=='research_required' and unknown['answer'] is None)
        cycle=app('self_assessment','cycle',*(['--discover'] if discover else []))
        check('self_assessment',set(cycle['numerical_evaluations'])=={'chemistry','mathematics','physics'} and set(cycle['evaluations'])=={'psychology','behavioral_psychology'})
        check('numerical_exam_coverage',all(not item['missing_coverage'] for item in cycle['numerical_evaluations'].values()))
        check('feedback_and_rejection',all(item['feedback']['objectives'] and item['revision']['status']=='retain_baseline_for_research' for item in cycle['evaluations'].values()))
        check('baseline_preserved',digest(read_json(baseline))==baseline_digest)
        report['numerical_audits']={name:item['groups'] for name,item in cycle['numerical_evaluations'].items()}
        report['definition_audits']={name:item['benchmark']['groups'] for name,item in cycle['evaluations'].items()}
        if discover:
            jobs=cycle['discovery_jobs']
            report['discovery_jobs']=jobs
            check('live_discovery',set(j['profession'] for j in jobs if j['status']=='review_required')=={'biology','neuroscience'})
        e=app('expanded','ask','Explain neuroscience and synaptic transmission',expanded=True)
        check('curriculum_expansion',e['answer']['concept']=='synaptic_transmission' and e['recruitment']['candidates']['biology']['origin']=='trained' and e['recruitment']['candidates']['neuroscience']['origin']=='trained')
        e2=app('expanded_restart','ask','Explain neuroscience and synaptic transmission',expanded=True)
        check('expanded_restart',e2['recruitment']['candidates']['neuroscience']['origin']=='restored' and e2['answer']==e['answer'])
        ec=app('expanded_assessment','cycle',expanded=True)
        check('expanded_self_assessment',set(ec['evaluations'])=={'psychology','behavioral_psychology','biology','neuroscience'} and all('benchmark' in item for item in ec['evaluations'].values()))
        report['expanded_audits']={name:item['benchmark']['groups'] for name,item in ec['evaluations'].items()}
    except (OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired) as exc:
        report['error_type']=type(exc).__name__
        report['error']=str(exc)[:500]
        return finish('acceptance_attention_required')
    return finish('research_application_checks_passed')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',default='local_runs')
    p.add_argument('--discover',action='store_true')
    args=p.parse_args()
    report=run(args.output,discover=args.discover)
    print(json.dumps(report,indent=2))
    return 0 if report['status']=='research_application_checks_passed' else 1


if __name__=='__main__':
    raise SystemExit(main())
