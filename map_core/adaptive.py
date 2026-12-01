"""Experimental, deterministic named-discipline routing policy."""
import re

def choose(question, expert_names, max_calls):
    """Choose a full hybrid only for two explicitly named disciplines."""
    if type(max_calls) is not int or max_calls < 1:
        raise ValueError('invalid call budget')
    phrase=' '+' '.join(re.findall(r'\w+',question.casefold()))+' '
    matches=set()
    for name in expert_names:
        normalized=' '.join(re.findall(r'\w+',name.casefold()))
        if normalized and ' '+normalized+' ' in phrase:
            matches.add(normalized)
    return 'hybrid' if len(matches)>=2 and max_calls>=7 else 'single'
