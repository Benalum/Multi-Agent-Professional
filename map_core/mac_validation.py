"""One-command local research validation; live acquisition is opt-in."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from .profession_network import train, read_json
from .shared_knowledge import KnowledgeStore, import_network
from .recruitment import recruit
from .profession_gaps import GapStore
from .education_jobs import plan as plan_education
from .definition_exam import evaluate as evaluate_definition
from .education_feedback import objectives as education_objectives
from .curriculum_revision import experiment as revise_curriculum
from .source_manifest import load_manifest, validate
from .lesson_checkpoint import digest


def run(output, live=False, *, discover=False, runner=subprocess.run):
    root=Path(output)
    root.mkdir(parents=True,exist_ok=True)
    directory=Path(tempfile.mkdtemp(prefix='validation-',dir=root))
    report={'directory':str(directory),'training_authorized':False,'promotion_authorized':False}
    def finish(status):
        report['status']=status
        (directory/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        return report
    def command(name,args,timeout):
        path=directory/(name+'.log')
        try:
            with path.open('x',encoding='utf-8') as log:
                result=runner([sys.executable,*args],stdout=log,stderr=subprocess.STDOUT,timeout=timeout,check=False)
            return {'exit_code':result.returncode,'log':str(path)}
        except subprocess.TimeoutExpired:
            return {'status':'timed_out','log':str(path)}
    report['tests']=command('tests',['-m','unittest','discover','-s','tests','-v'],120)
    if report['tests'].get('exit_code')!=0:
        return finish('tests_failed')
    config='examples/professions_extended.json'
    network,models=train(config,directory)
    report['models']=models
    report['knowledge']=import_network(KnowledgeStore(directory/'knowledge.sqlite'),config)
    report['collaboration']=network.plan(read_json('examples/profession_plan.json'))
    report['physics']=network.ask('Find final velocity after constant acceleration given initial velocity and time',{'initial_velocity_m_s':2,'acceleration_m_s2':3,'time_s':4})
    report['recruitment']=recruit('How does classical conditioning associate stimuli?', 'examples/profession_taxonomy.json',list(network.students),'examples/psychology_definitions.json',directory)
    local_ok=(report['collaboration']['status']=='candidate_answer' and report['collaboration']['answer']['value']==2.7 and report['physics']['status']=='candidate_answer' and report['physics']['answer']['value']==14 and all(report['recruitment']['candidates'].get(name,{}).get('answer',{}).get('concept')=='classical_conditioning' for name in ('psychology','behavioral_psychology')))
    report['followup_recruitment']=recruit('Explain neuroscience and synaptic transmission', 'examples/profession_taxonomy.json',list(network.students),'examples/psychology_definitions.json',directory)
    report['gap_priorities']=GapStore(directory/'profession_gaps.sqlite').priorities()
    followup=report['followup_recruitment']['candidates'].get('psychology',{})
    local_ok=(local_ok and followup.get('origin')=='restored' and followup.get('checkpoint')==report['recruitment']['candidates'].get('psychology',{}).get('checkpoint') and followup.get('answer',{}).get('status')=='abstain' and 'neuroscience' in report['followup_recruitment']['unresolved'] and any(g['profession']=='neuroscience' and g['reason']=='education_required' for g in report['gap_priorities']['historical_gaps']))
    report['education_plan']=plan_education(GapStore(directory/'profession_gaps.sqlite'), 'examples/profession_taxonomy.json', 'examples/expansion_sources.json', list(network.students)+list(report['recruitment']['candidates']))
    jobs={j['profession']:j for j in report['education_plan']['jobs']}
    local_ok=(local_ok and jobs.get('neuroscience',{}).get('action')=='discover_academic_sources' and jobs.get('psychology',{}).get('action')=='evaluate_research_candidate')
    report['definition_benchmarks']={name:evaluate_definition('examples/psychology_definitions.json',name,directory/'candidates','examples/definition_development_exam.json') for name in report['recruitment']['candidates']}
    report['education_feedback']={name:education_objectives(benchmark,'examples/psychology_definitions.json') for name,benchmark in report['definition_benchmarks'].items()}
    report['curriculum_revisions']={name:revise_curriculum('examples/psychology_definitions.json','examples/psychology_definitions_v2.json',name,directory/'candidates','examples/definition_development_exam.json','examples/definition_revision_challenge.json') for name in report['recruitment']['candidates']}
    # Report competency failures honestly; this is a software smoke test, not a deployment gate.
    report['competency_verified']=False
    if not local_ok:
        return finish('development_check_failed')
    if live:
        report['chemistry_acquisition']=command('chemistry',['-m','map_core.knowledge_cycle','--execute','--output',str(directory)],600)
        sources=load_manifest('examples/expansion_sources.json')
        report['additional_acquisitions']={}
        for name,spec in sources.items():
            entry=command(name,['-m','map_core.source_manifest','--manifest','examples/expansion_sources.json','--source',name,'--execute'],60)
            if entry.get('exit_code')==0:
                try:
                    evidence=read_json(entry['log'])
                    if not isinstance(evidence,dict) or evidence.get('source_id')!=name or evidence.get('spec_sha256')!=digest(spec) or evidence.get('url')!=validate(spec) or evidence.get('training_authorized') is not False or evidence.get('promotion_authorized') is not False:
                        raise ValueError('unexpected acquisition report')
                    entry['evidence_status']=evidence['status']
                    entry['equations']=len(evidence['equation_candidates'])
                    entry['matching_paragraphs']=evidence['matching_paragraphs']
                except (OSError,ValueError,KeyError,TypeError):
                    entry['evidence_status']='invalid_report'
            report['additional_acquisitions'][name]=entry
        if report['chemistry_acquisition'].get('exit_code')!=0 or any(r.get('exit_code')!=0 or r.get('evidence_status')!='review_required' for r in report['additional_acquisitions'].values()):
            return finish('acquisition_attention_required')
    if discover:
        report['literature_discovery']={}
        for name in ('biology','neuroscience'):
            entry=command('discovery_'+name,['-m','map_core.education_discovery','--database',str(directory/'profession_gaps.sqlite'),'--reports',str(directory/'discovery.sqlite'),'--profession',name,'--candidate','psychology','--execute'],60)
            if entry.get('exit_code')==0:
                try:
                    result=read_json(entry['log'])
                    if result['profession']!=name or result['job_id']!=jobs[name]['job_id'] or result['training_authorized'] is not False or result['promotion_authorized'] is not False:
                        raise ValueError('unexpected discovery report')
                    publications=result['publications']
                    if result.get('report_sha256')!=digest({k:v for k,v in result.items() if k!='report_sha256'}) or not isinstance(publications,list) or not 1<=len(publications)<=5 or any(not isinstance(pub,dict) or pub.get('status') not in ('excluded','metadata_only','license_review_required') for pub in publications) or all(pub['status']=='excluded' for pub in publications):
                        raise ValueError('invalid discovery evidence')
                    entry['evidence_status']=result['status']
                    entry['publications']=len(publications)
                except (OSError,ValueError,KeyError,TypeError):
                    entry['evidence_status']='invalid_report'
            report['literature_discovery'][name]=entry
        if any(e.get('exit_code')!=0 or e.get('evidence_status')!='review_required' or not 1<=e.get('publications',0)<=5 for e in report['literature_discovery'].values()):
            return finish('discovery_attention_required')
    return finish('development_checks_passed')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',default='local_runs')
    p.add_argument('--live',action='store_true')
    p.add_argument('--discover',action='store_true',help='attempt two bounded OpenAlex metadata searches')
    a=p.parse_args()
    result=run(a.output,a.live,discover=a.discover)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='development_checks_passed' else 1


if __name__=='__main__': raise SystemExit(main())
