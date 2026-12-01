"""Bounded experimental hybrids; never automatically promote a model."""
from dataclasses import dataclass
from itertools import combinations
from . import Expert, Registry, Finding
from .collaboration import CollaborationResult

@dataclass(frozen=True)
class Hybrid:
    expert: Expert
    parents: tuple[str, str]

def propose_hybrids(registry, question, limit=1):
    if type(limit) is not int or limit < 0:
        raise ValueError('invalid hybrid limit')
    if not limit:
        return ()
    result = []
    for a,b in combinations(registry.route(question),2):
        parents = tuple(sorted((a.name,b.name)))
        name = 'hybrid: ' + ' + '.join(parents)
        if name in registry.experts:
            continue
        result.append(Hybrid(Expert(name,a.topics | b.topics),parents))
        if len(result) >= limit:
            break
    return tuple(result)

class HybridNetwork:
    """One temporary hybrid and two parents, with frozen first-pass notes."""
    def __init__(self, registry, provider, max_calls=6, max_tokens=256):
        if any(type(v) is not int or v < 1 for v in (max_calls,max_tokens)):
            raise ValueError('invalid budget')
        self.registry, self.provider = registry, provider
        self.max_calls, self.max_tokens = max_calls,max_tokens
    def ask(self, question):
        proposals = propose_hybrids(self.registry,question) if self.max_calls >= 3 else ()
        if not proposals:
            from .collaboration import CollaborativeNetwork
            return CollaborativeNetwork(self.registry,self.provider,self.max_calls,self.max_tokens).ask(question)
        h = proposals[0]
        experts = [self.registry.experts[n] for n in h.parents] + [h.expert]
        initial, reviews, errors = [], [], []
        calls = 0
        def consult(e,notes,target,phase):
            nonlocal calls
            calls += 1
            try:
                answer = self.provider.answer(e,question,notes,self.max_tokens)
                if not isinstance(answer,str) or not answer.strip():
                    raise ValueError('invalid answer')
                target.append(Finding(e.name,answer))
            except Exception:
                errors.append(phase+':'+e.name)
        for e in experts:
            consult(e,(),initial,'independent')
        for e in experts:
            if calls >= self.max_calls:
                break
            if not any(f.expert == e.name for f in initial):
                continue
            allowed = h.parents if e == h.expert else (h.expert.name,)
            notes = tuple(f.expert+': '+f.text for f in initial if f.expert in allowed)
            if notes:
                consult(e,notes,reviews,'review')
        return CollaborationResult(tuple(initial),tuple(reviews),tuple(errors),calls,'unverified' if initial else 'abstain')
