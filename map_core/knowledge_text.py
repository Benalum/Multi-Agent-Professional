"""Controlled text interface to the scratch-trained chemistry specialist."""
import argparse
import json
import math
import re
from .knowledge_first import Router, KNOWLEDGE, answer

# Explicit requested outputs, not unrestricted language understanding.
TARGETS = {
    'gibbs': r'gibbs free energy|gibbs energy|thermodynamic free energy',
    'dilution': r'final molarity of (?:a |the )?diluted (?:stock )?solution|diluted concentration',
    'ideal_gas': r'ideal gas pressure|gas pressure using (?:the )?ideal gas law',
    'first_order': r'remaining fraction after first[- ]order decay|first[- ]order decay remaining fraction',
}
# Unit conversions into the original solver's canonical fields.
FIELDS = {
    'enthalpy': ('enthalpy_kj_mol', {'kJ/mol': (1,0), 'J/mol': (.001,0)}),
    'entropy': ('entropy_j_mol_k', {'J/mol/K': (1,0), 'kJ/mol/K': (1000,0)}),
    'temperature': ('temperature_k', {'K': (1,0), '°C': (1,273.15)}),
    'initial molarity': ('initial_molarity', {'mol/L': (1,0), 'mol/l': (1,0), 'M': (1,0)}),
    'initial volume': ('initial_volume_ml', {'mL': (1,0), 'ml': (1,0), 'L': (1000,0), 'l': (1000,0)}),
    'final volume': ('final_volume_ml', {'mL': (1,0), 'ml': (1,0), 'L': (1000,0), 'l': (1000,0)}),
    'amount': ('moles', {'mol': (1,0)}),
    'volume': ('volume_l', {'L': (1,0), 'l': (1,0), 'mL': (.001,0), 'ml': (.001,0)}),
    'rate constant': ('rate_per_s', {'1/s': (1,0), '1/min': (1/60,0)}),
    'time': ('time_s', {'s': (1,0), 'min': (60,0)}),
}
NUMBER = r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?'
QUANTITY = re.compile(r'('+'|'.join(FIELDS)+r')\s*(?:=|is)?\s*('+NUMBER+r')\s*([^\s]+)',re.IGNORECASE)

def parse(question):
    if not isinstance(question,str) or not 1 <= len(question) <= 2000:
        raise ValueError('invalid text length')
    text = ' '.join(question.replace('−','-').split()).rstrip('?.')
    parts = re.split(r'\s+(?:given|with)\s+',text,flags=re.IGNORECASE)
    if len(parts)!=2:
        raise ValueError('use a requested calculation followed by given quantities')
    request, quantities = parts
    request = request.lower()
    label = next((name for name,pattern in TARGETS.items()
                  if re.fullmatch(r'(?:calculate|find|determine) (?:the )?(?:'+pattern+r')',request)),None)
    if label is None:
        raise ValueError('unsupported requested calculation')
    values = {}
    # Accept commas, semicolons, or the word and; no unparsed clauses.
    for part in re.split(r'\s*[,;]\s*(?:and\s+)?|\s+and\s+', quantities, flags=re.IGNORECASE):
        match = QUANTITY.fullmatch(part)
        if not match:
            raise ValueError('unrecognized quantity; use a named value and explicit unit')
        name, raw, unit = match.groups()
        field, units = FIELDS[name.lower()]
        if field in values or unit not in units:
            raise ValueError('duplicate quantity or unsupported unit')
        scale,offset = units[unit]
        value = float(raw)*scale+offset
        if not math.isfinite(value):
            raise ValueError('nonfinite quantity')
        values[field] = value
    if set(values)!=set(KNOWLEDGE[label][1]):
        raise ValueError('missing or unexpected quantities')
    return request,label,values

def ask(router, question):
    try:
        request,expected,values = parse(question)
    except ValueError as exc:
        return {'status':'abstain','reason':str(exc)}
    result = answer(router,request,values)
    # Independent grammar target is a safety check, never an override.
    if result['concept'] != expected:
        return {'status':'abstain','reason':'trained router and requested output disagree',
                'routing_score':result['routing_score']}
    return {**result,'canonical_quantities':values,'pretrained_weights':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('question')
    args=parser.parse_args()
    result=ask(Router(),args.question)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='solved' else 1

if __name__=='__main__': raise SystemExit(main())
