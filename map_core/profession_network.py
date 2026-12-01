"""Bounded research network of independently trained curriculum specialists."""
import argparse
import json
import math
from pathlib import Path
import re
import tempfile
from . import Expert, Registry
from .lesson_engine import load, number
from .lesson_checkpoint import save, restore, digest


def read_json(path):
    with Path(path).open('rb') as f:
        raw = f.read(65537)
    if len(raw) > 65536:
        raise ValueError('configuration too large')
    return json.loads(raw)


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r'[a-z][a-z0-9_]{0,63}', value) is not None


def configure(path):
    path = Path(path).resolve()
    config = read_json(path)
    if not isinstance(config, dict) or set(config) != {'catalogs','professions','links'}:
        raise ValueError('invalid network configuration')
    catalogs, professions, links = (config[k] for k in ('catalogs','professions','links'))
    if not isinstance(catalogs,list) or not 1<=len(catalogs)<=16:
        raise ValueError('invalid catalogs')
    knowledge = {}
    for name in catalogs:
        if not isinstance(name,str) or Path(name).name != name or not name.endswith('.json'):
            raise ValueError('catalog must be a local JSON filename')
        target = (path.parent/name).resolve()
        if target.parent != path.parent:
            raise ValueError('catalog outside configuration directory')
        for lesson in load(target):
            key = lesson['id']
            if not identifier(key) or (key in knowledge and knowledge[key] != lesson):
                raise ValueError('conflicting or invalid shared concept')
            knowledge[key] = lesson
    if not isinstance(professions,list) or not 1<=len(professions)<=16:
        raise ValueError('invalid professions')
    registry = Registry()
    curricula = {}
    for spec in professions:
        if not isinstance(spec,dict) or set(spec)!={'id','topics','concepts'}:
            raise ValueError('invalid profession')
        name,topics,concepts = (spec[k] for k in ('id','topics','concepts'))
        if not identifier(name) or name in curricula or not isinstance(topics,list) or not 1<=len(topics)<=64 or any(not identifier(t) for t in topics):
            raise ValueError('invalid profession identity or topics')
        if not isinstance(concepts,list) or not 2<=len(concepts)<=16 or any(not identifier(c) or c not in knowledge for c in concepts) or len(set(concepts))!=len(concepts):
            raise ValueError('invalid curriculum references')
        registry.register(Expert(name,frozenset(topics)))
        curricula[name] = [knowledge[c] for c in concepts]
    if not isinstance(links,list) or len(links)>64:
        raise ValueError('invalid links')
    allowed = set()
    for link in links:
        if not isinstance(link,dict) or set(link)!={'from','to','field','unit'}:
            raise ValueError('invalid link')
        a,b,field,unit = (link[k] for k in ('from','to','field','unit'))
        if any(not identifier(x) for x in (a,b,field)) or a not in knowledge or b not in knowledge or field not in knowledge[b]['fields'] or unit!=knowledge[a]['unit']:
            raise ValueError('invalid link concept, field or unit')
        allowed.add((a,b,field,unit))
    return registry,knowledge,curricula,allowed


class Professionals:
    def __init__(self, registry, students, links, max_calls=8):
        if type(max_calls) is not int or not 1<=max_calls<=16:
            raise ValueError('invalid call budget')
        self.registry,self.students,self.links,self.max_calls = registry,students,links,max_calls

    def ask(self, question, values):
        if not isinstance(question,str) or not 1<=len(question)<=2000 or not isinstance(values,dict):
            raise ValueError('invalid question or values')
        findings = []
        for expert in self.registry.route(question)[:self.max_calls]:
            findings.append({'profession':expert.name,**self.students[expert.name].answer(question,values)})
        solved = [f for f in findings if f['status']=='solved']
        agreement = bool(solved) and all(f['concept']==solved[0]['concept'] and f['unit']==solved[0]['unit'] and math.isclose(f['value'],solved[0]['value'],rel_tol=1e-9,abs_tol=1e-12) for f in solved)
        return {'status':'candidate_answer' if agreement else 'conflict' if solved else 'abstain',
                'answer':solved[0] if agreement else None,'findings':findings,
                'gap_proposal':{'question':question,'reason':'no routed specialist solved the request','approved':False} if not solved else None,
                'promotion_authorized':False}

    def plan(self, steps):
        if not isinstance(steps,list) or not 1<=len(steps)<=self.max_calls:
            raise ValueError('plan exceeds call budget')
        results = {}
        for step in steps:
            if not isinstance(step,dict) or set(step)!={'id','profession','concept','question','values','inputs'}:
                raise ValueError('invalid plan step')
            key,profession,concept = (step[k] for k in ('id','profession','concept'))
            if any(not identifier(x) for x in (key,profession,concept)) or key in results or profession not in self.students or concept not in self.students[profession].lessons:
                raise ValueError('unknown or duplicate plan target')
            if not isinstance(step['values'],dict) or not isinstance(step['inputs'],dict) or set(step['values']) & set(step['inputs']):
                raise ValueError('invalid input bindings')
            values = dict(step['values'])
            for v in values.values(): number(v)
            for field,prior in step['inputs'].items():
                if not identifier(prior) or prior not in results:
                    raise ValueError('unknown or forward dependency')
                finding = results[prior]
                if (finding['concept'],concept,field,finding['unit']) not in self.links:
                    raise ValueError('unapproved knowledge link')
                values[field] = finding['value']
            finding = self.students[profession].answer(step['question'],values)
            if finding['status']!='solved' or finding['concept']!=concept:
                return {'status':'abstain','failed_step':key,'findings':results,'promotion_authorized':False}
            results[key] = {'profession':profession,'inputs':dict(step['inputs']),**finding}
        return {'status':'candidate_answer','answer':results[key],'findings':results,'promotion_authorized':False}


def train(config_path, output):
    registry,knowledge,curricula,links = configure(config_path)
    root = Path(output)
    root.mkdir(parents=True,exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='professions-',dir=root))
    students,reports = {},{}
    for name,lessons in curricula.items():
        curriculum = directory/(name+'.lessons.json')
        curriculum.write_text(json.dumps(lessons,indent=2),encoding='utf-8')
        checkpoint = directory/(name+'.weights.json')
        reports[name] = save(curriculum,checkpoint)
        students[name] = restore(curriculum,checkpoint)
    network = Professionals(registry,students,links)
    return network,{'directory':str(directory),'models':reports,'shared_concepts':len({l['id'] for ls in curricula.values() for l in ls}),
                    'curriculum_references':sum(map(len,curricula.values())),
                    'catalog_sha256':digest(knowledge),'promotion_authorized':False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',default='examples/professions.json')
    p.add_argument('--output',default='local_runs')
    p.add_argument('--plan',default='examples/profession_plan.json')
    a = p.parse_args()
    steps = read_json(a.plan)
    network,report = train(a.config,a.output)
    report['collaboration'] = network.plan(steps)
    path = Path(report['directory'])/'summary.json'
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
    return 0 if report['collaboration']['status']=='candidate_answer' else 1


if __name__=='__main__': raise SystemExit(main())
