"""Bounded, taxonomy-guided requests for missing professions; never deploy models."""
import argparse
import json
import re
from pathlib import Path
from .profession_network import identifier, read_json, configure
from .lesson_checkpoint import digest


def tokens(text):
    return ' '.join(re.findall(r'[a-z0-9]+', text.casefold()))


def load_taxonomy(path):
    data = read_json(path)
    if not isinstance(data,list) or not 1<=len(data)<=128:
        raise ValueError('invalid taxonomy size')
    nodes = {}
    for node in data:
        if not isinstance(node,dict) or set(node)!={'id','parents','terms','role','sources'}:
            raise ValueError('invalid taxonomy node')
        name = node['id']
        if not identifier(name) or name in nodes or node['role'] not in ('coordinator','specialist'):
            raise ValueError('invalid node identity or role')
        for key in ('parents','sources'):
            values = node[key]
            if not isinstance(values,list) or len(values)>8 or any(not identifier(v) for v in values) or len(set(values))!=len(values):
                raise ValueError('invalid node references')
        terms = node['terms']
        if not isinstance(terms,list) or not 1<=len(terms)<=24 or any(not isinstance(t,str) or not 1<=len(t)<=80 or not tokens(t) for t in terms):
            raise ValueError('invalid routing terms')
        nodes[name] = node
    visited = set()
    def visit(name, path):
        if name not in nodes or name in path:
            raise ValueError('missing parent or cyclic taxonomy')
        if name in visited:
            return
        for parent in nodes[name]['parents']:
            visit(parent,path|{name})
        visited.add(name)
    for name in nodes:
        visit(name,set())
    return nodes


def discover(question, nodes, available, max_new=12):
    if not isinstance(question,str) or not 1<=len(question.strip())<=2000 or type(max_new) is not int or not 1<=max_new<=32:
        raise ValueError('invalid discovery input')
    if not isinstance(available,(set,list,tuple)) or any(not identifier(a) for a in available):
        raise ValueError('invalid available professions')
    text = ' '+tokens(question)+' '
    matches = {name for name,node in nodes.items() if any(' '+tokens(t)+' ' in text for t in node['terms'])}
    required = []
    def include(name):
        if name in required:
            return
        for parent in nodes[name]['parents']:
            include(parent)
        required.append(name)
    for name in sorted(matches):
        include(name)
    missing = [name for name in required if name not in available]
    requested = [{'id':name,'role':nodes[name]['role'],'parents':nodes[name]['parents'],
                  'source_candidates':nodes[name]['sources'], 'status':'education_required' if nodes[name]['role']=='specialist' else 'coordination_required'}
                 for name in missing[:max_new]]
    optional = sorted(name for name,node in nodes.items() if name not in required and any(p in matches for p in node['parents']))
    return {'status':'taxonomy_gap' if not matches else 'budget_exceeded' if len(missing)>max_new else 'expansion_required' if missing else 'registered',
            'matched':sorted(matches),'required':required,'requested':requested,
            'deferred':missing[max_new:],'optional_specialties':optional,
            'taxonomy_sha256':digest(nodes),'question_sha256':digest(question),
            'competency_verified':False,'training_authorized':False,'promotion_authorized':False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--taxonomy',default='examples/profession_taxonomy.json')
    p.add_argument('--config',default='examples/professions.json')
    p.add_argument('--question',required=True)
    p.add_argument('--max-new',type=int,default=12)
    p.add_argument('--output')
    a = p.parse_args()
    nodes = load_taxonomy(a.taxonomy)
    registry,_,_,_ = configure(a.config)
    result = discover(a.question,nodes,list(registry.experts),a.max_new)
    if a.output:
        with Path(a.output).open('x',encoding='utf-8') as f:
            json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
