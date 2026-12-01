"""Trusted-side research review packets; assertions do not grant training permission."""
import re
from .lesson_checkpoint import digest
from .profession_network import identifier
from .source_manifest import inspect, validate

REVIEW_FIELDS = {'packet_sha256','role','reviewer','decision','reference'}


def packet(store, snapshot, profession, concept, spec, raw):
    """Reinspect actual bytes and bind the exact stored revision to its source."""
    if not isinstance(snapshot,str) or not re.fullmatch(r'[0-9a-f]{64}',snapshot) or not identifier(profession) or not identifier(concept):
        raise ValueError('invalid knowledge identity')
    url = validate(spec)
    if profession not in spec['professions'] or concept not in spec['concepts']:
        raise ValueError('source not associated with requested curriculum')
    record = next((r for r in store.curriculum(snapshot,profession) if r['concept']==concept),None)
    if record is None:
        raise ValueError('concept not in snapshot')
    evidence = inspect(spec,raw)
    if evidence['status'] != 'review_required':
        raise ValueError('no candidate evidence')
    if record['source'] != url or record['source_sha256'] != evidence['source_sha256']:
        raise ValueError('knowledge source or byte fingerprint mismatch')
    binding = {'schema':1,'snapshot_sha256':snapshot,'profession':profession,'concept':concept,
               'record_sha256':digest(record),'source_url':url,'source_sha256':evidence['source_sha256'],
               'source_spec_sha256':evidence['spec_sha256'],'evidence_sha256':digest(evidence),
               'license_reference':evidence['license_reference']}
    return {**binding,'packet_sha256':digest(binding),'status':'review_required',
            'training_authorized':False,'promotion_authorized':False}


def assess(store, snapshot, profession, concept, spec, raw, reviews):
    """Validate explicit, locally supplied review assertions against a fresh packet.

    Reviewer identities are caller assertions, not authenticated credentials.
    The result is never an authorization to train or deploy.
    """
    current = packet(store,snapshot,profession,concept,spec,raw)
    if not isinstance(reviews,list) or len(reviews)>2:
        raise ValueError('invalid review count')
    roles, reviewers = {}, set()
    for review in reviews:
        if not isinstance(review,dict) or set(review)!=REVIEW_FIELDS:
            raise ValueError('invalid review schema')
        role, reviewer, decision, reference = (review[k] for k in ('role','reviewer','decision','reference'))
        if role not in ('scientific','rights') or role in roles or not identifier(reviewer) or reviewer in reviewers:
            raise ValueError('invalid or non-independent reviewer identity')
        if decision not in ('accept','reject') or not isinstance(reference,str) or not 1<=len(reference.strip())<=1000:
            raise ValueError('invalid review decision or reference')
        if review['packet_sha256']!=current['packet_sha256']:
            raise ValueError('review packet mismatch')
        roles[role]=review
        reviewers.add(reviewer)
    status = ('review_rejected' if any(r['decision']=='reject' for r in roles.values()) else
              'review_assertions_complete' if len(roles)==2 else 'review_required')
    return {'packet':current,'status':status,'review_sha256':{role:digest(r) for role,r in sorted(roles.items())},
            'missing_roles':sorted({'scientific','rights'}-roles.keys()),
            'reviewer_identity_verified':False,'scientific_correctness_verified':False,
            'license_permission_verified':False,'training_authorized':False,'promotion_authorized':False}
