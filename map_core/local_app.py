"""Persistent local MAP research application. All findings remain unverified."""
import argparse
import json
import os
from pathlib import Path
import tempfile

from .candidate_cache import get_candidate
from .curriculum_revision import experiment
from .definition_exam import evaluate
from .education_feedback import objectives
from .education_jobs import plan
from .lesson_checkpoint import canonical, digest, save, restore
from .profession_discovery import load_taxonomy
from .profession_gaps import GapStore
from .profession_network import configure, Professionals
from .numerical_audit import audit
from .recruitment import load_definitions, recruit


class LocalMAP:
    def __init__(self, root, examples='examples', catalog=None):
        self.root=Path(root)
        self.root.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.examples=Path(examples)
        self.taxonomy=self.examples/'profession_taxonomy.json'
        self.catalog=Path(catalog) if catalog is not None else self.examples/'psychology_definitions.json'
        self.manifest=self.examples/'expansion_sources.json'
        self.nodes=load_taxonomy(self.taxonomy)
        self.registry,_,self.curricula,self.links=configure(self.examples/'professions_extended.json')
        self.records,self.roles=load_definitions(self.catalog)
        if set(self.curricula)&set(self.roles):
            raise ValueError('ambiguous numerical and definition roles')
        if any(n not in self.nodes or self.nodes[n]['role']!='specialist' for n in set(self.curricula)|set(self.roles)):
            raise ValueError('curriculum role missing from taxonomy')
        self.gaps=GapStore(self.root/'profession_gaps.sqlite')

    def numerical(self, name):
        lessons=self.curricula[name]
        folder=self.root/'numerical'/name/digest(lessons)
        folder.mkdir(mode=0o700,parents=True,exist_ok=True)
        curriculum=folder/'lessons.json'
        data=canonical(lessons)
        if not curriculum.exists():
            with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
                temp=Path(f.name)
                try:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
                    f.close()
                    try: os.link(temp,curriculum)
                    except FileExistsError: pass
                finally: temp.unlink(missing_ok=True)
        with curriculum.open('rb') as f:
            if f.read(65537)!=data:
                raise ValueError('cached curriculum mismatch')
        checkpoint=folder/'weights.json'
        origin='restored'
        if not checkpoint.exists():
            try:
                save(curriculum,checkpoint)
                origin='trained'
            except FileExistsError:
                pass
        return restore(curriculum,checkpoint), {'checkpoint':str(checkpoint),'origin':origin}

    def ask(self, question, values=None):
        if not isinstance(question,str) or not 1<=len(question.strip())<=2000:
            raise ValueError('invalid question')
        if values is not None and (not isinstance(values,dict) or len(values)>12):
            raise ValueError('invalid numerical values')
        report=recruit(question,self.taxonomy,list(self.curricula),self.catalog,self.root)
        matched=set(report['proposal']['matched'])
        findings=[]
        numerical={}
        if values is not None:
            experts=self.registry.route(question)[:8]
            students={}
            for expert in experts:
                students[expert.name],numerical[expert.name]=self.numerical(expert.name)
            network=Professionals(self.registry,students,self.links)
            result=network.ask(question,values)
            findings.extend(f for f in result['findings'] if f['status']=='solved')
        else:
            findings.extend({'profession':name,**c['answer']} for name,c in report['candidates'].items()
                            if name in matched and c['answer']['status']=='candidate_answer')
        required={n for n in matched if self.nodes[n]['role']=='specialist'}
        missing=sorted(required-{f['profession'] for f in findings})
        # Do not substitute an available parent for an unanswered requested specialty.
        identities={(f['concept'],f.get('unit'),f.get('value'),f.get('statement')) for f in findings}
        status=('research_required' if missing or not findings else 'conflict' if len(identities)!=1 else 'candidate_answer')
        return {'status':status,'answer':findings[0] if status=='candidate_answer' else None,
                'findings':findings,'missing_answers':missing,'recruitment':report,
                'numerical_models':numerical,'competency_verified':False,'promotion_authorized':False}

    def existing(self):
        found={}
        for name,keys in self.roles.items():
            try:
                _,path,_=get_candidate(self.root/'candidates',name,self.records,keys,restore_only=True)
            except FileNotFoundError:
                continue
            found[name]=str(path)
        return found

    def status(self):
        candidates=self.existing()
        return {'definition_candidates':candidates,'numerical_professions':sorted(self.curricula),
                'education_plan':plan(self.gaps,self.taxonomy,self.manifest,list(self.curricula)+list(candidates)),
                'competency_verified':False,'promotion_authorized':False}

    def cycle(self):
        # Reevaluate existing candidates; never train on examination questions.
        state=self.status()
        evaluations={}
        numerical_evaluations={}
        for name in self.curricula:
            exam_path=self.examples/('numerical_exam_'+name+'.json')
            if not exam_path.is_file():
                numerical_evaluations[name]={'status':'exam_required'}
                continue
            student,model=self.numerical(name)
            numerical_evaluations[name]={**audit(student,exam_path),'model':model}
        default_exam=self.examples/'definition_development_exam.json'
        revised=self.examples/'psychology_definitions_v2.json'
        challenge=self.examples/'definition_revision_challenge.json'
        for name in state['definition_candidates']:
            exam=self.examples/('definition_exam_'+name+'.json')
            if not exam.is_file() and name in ('psychology','behavioral_psychology'):
                exam=default_exam
            if not exam.is_file():
                evaluations[name]={'status':'exam_required'}
                continue
            benchmark=evaluate(self.catalog,name,self.root/'candidates',exam)
            feedback=objectives(benchmark,self.catalog)
            entry={'benchmark':benchmark,'feedback':feedback,'status':'education_required' if feedback['objectives'] else 'further_review_required'}
            if feedback['objectives'] and self.catalog.resolve()==(self.examples/'psychology_definitions.json').resolve() and revised.is_file() and challenge.is_file():
                entry['revision']=experiment(self.catalog,revised,name,self.root/'candidates',exam,challenge)
            evaluations[name]=entry
        report={**state,'evaluations':evaluations,'numerical_evaluations':numerical_evaluations,'status':'research_cycle_complete',
                'training_authorized':False}
        folder=Path(tempfile.mkdtemp(prefix='cycle-',dir=self.root))
        path=folder/'summary.json'
        path.write_text(json.dumps(report,indent=2),encoding='utf-8')
        return dict(report,report_path=str(path))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',default='local_runs/app')
    p.add_argument('--examples',default='examples',help='trusted local curriculum package')
    p.add_argument('--catalog',help='trusted local definition curriculum package; replaces default catalog')
    sub=p.add_subparsers(dest='command',required=True)
    ask=sub.add_parser('ask')
    ask.add_argument('question')
    ask.add_argument('--values',help='JSON object of numerical quantities in curriculum units')
    sub.add_parser('status')
    sub.add_parser('cycle')
    sub.add_parser('demo')
    a=p.parse_args()
    app=LocalMAP(a.root,a.examples,a.catalog)
    if a.command=='ask':
        report=app.ask(a.question,json.loads(a.values) if a.values is not None else None)
    elif a.command=='status':
        report=app.status()
    elif a.command=='cycle':
        report=app.cycle()
    else:
        report={'density':app.ask('Find density from sample mass and volume',{'mass_g':81,'volume_ml':30}),
                'psychology':app.ask('How does classical conditioning associate stimuli?'),
                'neuroscience':app.ask('Explain neuroscience and synaptic transmission'),
                'cycle':app.cycle()}
    print(json.dumps(report,indent=2))
    return 0


if __name__=='__main__': raise SystemExit(main())
