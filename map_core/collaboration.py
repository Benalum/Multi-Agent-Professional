"""Independent first-pass reasoning followed by bounded peer review."""
from dataclasses import dataclass
from . import Finding

@dataclass(frozen=True)
class CollaborationResult:
    independent: tuple[Finding, ...]
    reviews: tuple[Finding, ...]
    errors: tuple[str, ...]
    calls: int
    status: str

class CollaborativeNetwork:
    def __init__(self, registry, provider, max_calls=8, max_tokens=256):
        if any(type(v) is not int or v < 1 for v in (max_calls, max_tokens)):
            raise ValueError('invalid budget')
        self.registry, self.provider = registry, provider
        self.max_calls, self.max_tokens = max_calls, max_tokens

    def ask(self, question):
        independent, reviews, errors = [], [], []
        calls = 0
        selected = self.registry.route(question)[:max(1, self.max_calls // 2)]
        def consult(expert, notes, target, phase):
            nonlocal calls
            calls += 1
            try:
                answer = self.provider.answer(expert, question, notes, self.max_tokens)
                if not isinstance(answer, str) or not answer.strip():
                    raise ValueError('invalid response')
                target.append(Finding(expert.name, answer))
            except Exception:
                errors.append(phase + ':' + expert.name)
        for expert in selected:
            consult(expert, (), independent, 'independent')
        for expert in selected:
            if calls >= self.max_calls:
                break
            if not any(f.expert == expert.name for f in independent):
                continue
            notes = tuple(f.expert + ': ' + f.text for f in independent if f.expert != expert.name)
            if notes:
                consult(expert, notes, reviews, 'review')
        return CollaborationResult(tuple(independent), tuple(reviews), tuple(errors), calls,
                                   'unverified' if independent else 'abstain')
