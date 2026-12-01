"""Prepare an immutable research revision from supplied source bytes, never train."""
from .knowledge_provenance import packet
from .lesson_checkpoint import digest
from .profession_network import identifier
from .shared_knowledge import validate as validate_record
from .source_manifest import inspect


def propose(store, snapshot, profession, concept, spec, raw, content):
    if not identifier(profession) or not identifier(concept):
        raise ValueError('invalid revision identity')
    old = store._read('knowledge_snapshots', snapshot)
    records = {key:store.record(key) for key in old['records']}
    references = {name:[records[key]['concept'] for key in keys] for name,keys in old['professions'].items()}
    if profession not in references or concept not in references[profession]:
        raise ValueError('unknown curriculum concept')
    evidence = inspect(spec,raw)
    if profession not in spec['professions'] or concept not in spec['concepts'] or evidence['status']!='review_required':
        raise ValueError('no associated candidate evidence')
    key = next(k for k,r in records.items() if r['concept']==concept)
    replacement = dict(records[key],source=evidence['url'],source_sha256=evidence['source_sha256'],content=content)
    validate_record(replacement)
    if digest(replacement)==key:
        raise ValueError('revision unchanged')
    records[key]=replacement
    version=store.publish(list(records.values()),references)['snapshot']
    affected=sorted(name for name,concepts in references.items() if concept in concepts)
    review=packet(store,version,profession,concept,spec,raw)
    return {'previous_snapshot':snapshot,'candidate_snapshot':version,'previous_record_sha256':key,
            'candidate_record_sha256':digest(replacement),'affected_professions':affected,
            'review_packet':review,'status':'review_required','training_authorized':False,'promotion_authorized':False}
