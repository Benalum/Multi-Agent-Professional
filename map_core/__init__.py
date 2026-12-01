"""Minimal, unverified professional network."""
from dataclasses import dataclass
from typing import Protocol
import re

@dataclass(frozen=True)
class Expert:
    name: str
    topics: frozenset[str]
    competency: float = 0.0
    def __post_init__(self):
        if not self.name or not self.topics or not 0 <= self.competency <= 1:
            raise ValueError('invalid expert')

class Registry:
    def __init__(self):
        self.experts = {}
    def register(self, expert: Expert):
        if expert.name in self.experts:
            raise ValueError('duplicate expert')
        self.experts[expert.name] = expert
    def remove(self, name: str):
        del self.experts[name]
    def route(self, question: str):
        words = set(re.findall(r'\w+', question.lower()))
        phrase = ' '.join(re.findall(r'\w+', question.lower()))
        matches = []
        for e in self.experts.values():
            name = ' '.join(re.findall(r'\w+', e.name.lower()))
            explicit = bool(name and (' '+name+' ') in (' '+phrase+' '))
            score = len(words & e.topics)
            if explicit or score:
                matches.append((explicit, score, e))
        return [e for _, _, e in sorted(matches, key=lambda x: (-x[0], -x[1], -x[2].competency, x[2].name))]

class Provider(Protocol):
    def answer(self, expert: Expert, question: str, peer_notes: tuple[str, ...], max_tokens: int) -> str: ...

@dataclass(frozen=True)
class Finding:
    expert: str
    text: str
    verified: bool = False

@dataclass(frozen=True)
class Result:
    findings: tuple[Finding, ...]
    errors: tuple[str, ...]
    status: str

class Network:
    def __init__(self, registry: Registry, provider: Provider, max_calls=4, max_tokens=256):
        if type(max_calls) is not int or type(max_tokens) is not int or min(max_calls, max_tokens) < 1:
            raise ValueError('invalid budget')
        self.registry, self.provider = registry, provider
        self.max_calls, self.max_tokens = max_calls, max_tokens
    def ask(self, question: str) -> Result:
        findings, errors = [], []
        for expert in self.registry.route(question)[:self.max_calls]:
            try:
                note = self.provider.answer(expert, question, tuple(f.text for f in findings), self.max_tokens)
                if not isinstance(note, str) or not note.strip():
                    raise ValueError('empty or invalid response')
                findings.append(Finding(expert.name, note))
            except Exception:
                errors.append(expert.name)
        return Result(tuple(findings), tuple(errors), 'unverified' if findings else 'abstain')
