"""Bounded generalist synthesis; never implies factual verification."""
from dataclasses import dataclass
from . import Expert

@dataclass(frozen=True)
class Synthesized:
    network: object
    answer: str | None
    calls: int
    status: str

def synthesize(network, provider, question, max_tokens=256):
    if type(max_tokens) is not int or max_tokens < 1:
        raise ValueError('invalid synthesis budget')
    result = network.ask(question)
    if not result.independent:
        return Synthesized(result,None,result.calls,'abstain')
    notes = tuple(phase + ' / ' + f.expert + ': ' + f.text
                  for phase, findings in [('initial',result.independent),('review',result.reviews)]
                  for f in findings)
    generalist = Expert('generalist synthesizer: reconcile disagreement and report uncertainty',frozenset({'synthesis'}))
    try:
        answer = provider.answer(generalist,question,notes,max_tokens)
        if not isinstance(answer,str) or not answer.strip():
            raise ValueError('invalid synthesis')
    except Exception:
        return Synthesized(result,None,result.calls+1,'synthesis_failed')
    return Synthesized(result,answer,result.calls+1,'unverified')
