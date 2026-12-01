"""Trusted-side candidate manifest preparation; no authorization to train."""
from dataclasses import dataclass, asdict
import hashlib
import json
from .config import load_limits
from .evaluation import exam_digest
from .research_records import screen_training

@dataclass(frozen=True)
class ReviewedDocument:
    publication_id: str
    sha256: str
    reviewer: str
    permission_reference: str

def prepare_manifest(expert, documents, catalog, exam_items, limits=None):
    if not isinstance(expert,str) or not expert.strip():
        raise ValueError('expert required')
    settings=load_limits(overrides=limits)
    exam_items=tuple(exam_items)
    screen_training([],exam_items)
    accepted=[]
    rejected=[]
    seen=set()
    for index,(review,content) in enumerate(documents):
        if index>=settings['curriculum_assignments']:
            raise ValueError('dataset batch limit exceeded')
        p=catalog.get(review.publication_id)
        reason=None
        if p is None or p.identifier!=review.publication_id or p.status!='license_review_required':
            reason='metadata_ineligible'
        elif not all(isinstance(v,str) and v.strip() for v in (review.reviewer,review.permission_reference)):
            reason='review_missing'
        elif not isinstance(content,bytes) or not 0<len(content)<=settings['document_bytes']:
            reason='invalid_content'
        elif hashlib.sha256(content).hexdigest()!=review.sha256:
            reason='digest_mismatch'
        else:
            try: text=content.decode('utf-8')
            except UnicodeDecodeError: reason='not_utf8_text'
            else:
                if not text.strip(): reason='empty_text'
                elif screen_training([text],exam_items): reason='question_overlap'
                elif review.sha256 in seen: reason='duplicate_content'
        if reason:
            rejected.append({'index':index,'reason':reason})
        else:
            seen.add(review.sha256)
            accepted.append(asdict(review))
    return {'expert':expert,'exam_sha256':exam_digest(exam_items),'limits':settings,
            'candidates':accepted,'rejected':rejected,'training_authorized':False}

def manifest_digest(manifest):
    return hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
