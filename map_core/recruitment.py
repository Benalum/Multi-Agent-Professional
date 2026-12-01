"""Research-only on-demand candidates from curated definition curricula."""
import argparse
import json
from pathlib import Path
import tempfile
from .lesson_engine import Student, words
from .lesson_checkpoint import digest
from .profession_network import identifier, read_json, configure
from .profession_discovery import load_taxonomy, discover
from .shared_knowledge import KnowledgeStore, validate


def load_definitions(path):
    data = read_json(path)
    if not isinstance(data,dict) or set(data)!={'records','professions'}:
        raise ValueError('invalid definitions catalog')
    records, professions = data['records'],data['professions']
    if not isinstance(records,list) or not 2<=len(records)<=64 or not isinstance(professions,dict) or not 1<=len(professions)<=16:
        raise ValueError('invalid catalog size')
    by_id = {}
    for item in records:
        if not isinstance(item,dict) or set(item)!={'concept','statement','source','phrases'}:
            raise ValueError('invalid definition')
        key = item['concept']
        record = {'concept':key,'kind':'definition','source':item['source'],'source_sha256':None,'content':{'statement':item['statement']}}
        validate(record)
        phrases=item['phrases']
        if key in by_id or not isinstance(phrases,list) or not 2<=len(phrases)<=20 or any(not isinstance(p,str) or not 1<=len(p)<=200 or not words(p) for p in phrases):
            raise ValueError('invalid definition phrases or duplicate')
        by_id[key] = (record,phrases)
    for name, keys in professions.items():
        if not identifier(name) or not isinstance(keys,list) or not 2<=len(keys)<=16 or any(not identifier(k) or k not in by_id for k in keys) or len(set(keys))!=len(keys):
            raise ValueError('invalid definition curriculum')
    return by_id,professions


def candidate_answer(student, records, question):
    features=student.features(question)
    probabilities=student.probs(features)
    best=max(range(len(probabilities)),key=probabilities.__getitem__)
    if len(features)<3 or probabilities[best]<.8:
        return {'status':'abstain'}
    record=records[student.ids[best]][0]
    return {'status':'candidate_answer','concept':record['concept'],'statement':record['content']['statement'],
            'source':record['source'],'scientific_review_completed':False,'promotion_authorized':False}


def recruit(question, taxonomy, available, catalog, output):
    nodes=load_taxonomy(taxonomy)
    proposal=discover(question,nodes,available)
    records,professions=load_definitions(catalog)
    root=Path(output)
    root.mkdir(parents=True,exist_ok=True)
    directory=Path(tempfile.mkdtemp(prefix='recruit-',dir=root))
    report={'directory':str(directory),'proposal':proposal,'candidates':{},'unresolved':[],
            'training_authorized':False,'promotion_authorized':False}
    # This trains only bundled hand-authored development fixtures, not fetched source material.
    selected={p['id']:professions[p['id']] for p in proposal['requested'] if p['role']=='specialist' and p['id'] in professions}
    if selected:
        keys=sorted({key for curriculum in selected.values() for key in curriculum})
        report['knowledge']=KnowledgeStore(directory/'knowledge.sqlite').publish([records[k][0] for k in keys],selected)
    for request in proposal['requested']:
        name=request['id']
        if name not in selected:
            report['unresolved'].append(name)
            continue
        lessons=[{'id':key,'phrases':records[key][1]} for key in selected[name]]
        student=Student(lessons)
        payload={'format':'map-definition-research-v1','ids':student.ids,'vocabulary':list(student.index),
                 'weights':student.weights,'curriculum_sha256':digest(lessons),'knowledge_snapshot':report['knowledge']['snapshot']}
        checkpoint=directory/(name+'.candidate.json')
        checkpoint.write_text(json.dumps({'payload':payload,'sha256':digest(payload)},indent=2),encoding='utf-8')
        report['candidates'][name]={'status':'research_candidate','parameters':len(student.ids)*(len(student.index)+1),
                                    'checkpoint':str(checkpoint),'answer':candidate_answer(student,records,question),
                                    'evaluation_required':True,'deployment_authorized':False}
    (directory/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--question',required=True)
    p.add_argument('--taxonomy',default='examples/profession_taxonomy.json')
    p.add_argument('--config',default='examples/professions_extended.json')
    p.add_argument('--catalog',default='examples/psychology_definitions.json')
    p.add_argument('--output',default='local_runs')
    a=p.parse_args()
    registry,_,_,_=configure(a.config)
    print(json.dumps(recruit(a.question,a.taxonomy,list(registry.experts),a.catalog,a.output),indent=2))


if __name__=='__main__': main()
