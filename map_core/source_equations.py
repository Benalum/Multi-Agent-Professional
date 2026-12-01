"""Extract bounded, non-executable MathML equation candidates for review."""
import argparse
import json
import hashlib
from html.parser import HTMLParser
from .source_intake import BASE, SECTIONS, MAX_BYTES, LICENSE_URL, download

LIMIT = 30
CONTAINERS = {'math','mrow','mfrac','msup','msub','msubsup','msqrt','semantics'}
ATOMS = {'mi','mn','mo','mtext'}


class MathCandidates(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = 0
        self.stack = []
        self.invalid = False
        self.results = []

    def handle_starttag(self, tag, attrs):
        tag = tag.split(':')[-1]
        if tag in ('script','style','template'):
            self.hidden += 1
        if self.hidden:
            return
        if tag == 'math' and not self.stack:
            self.invalid = False
        elif not self.stack:
            return
        if len(self.stack) >= 20:
            self.stack.clear()
            return
        if tag not in CONTAINERS | ATOMS:
            self.invalid = True
        self.stack.append([tag, []])

    def handle_data(self, data):
        if self.stack and not self.hidden:
            self.stack[-1][1].append(data)

    def handle_endtag(self, tag):
        tag = tag.split(':')[-1]
        if tag in ('script','style','template') and self.hidden:
            self.hidden -= 1
            return
        if self.hidden or not self.stack:
            return
        name, parts = self.stack.pop()
        if name != tag:
            self.stack.clear()
            return
        children = [p for p in (s.strip() for s in parts) if p]
        if name in ('mfrac','msup','msub') and len(children)==2:
            a,b = children
            op = {'mfrac':'/','msup':'^','msub':'_'}[name]
            value = '('+a+')'+op+'('+b+')'
        elif name == 'msubsup' and len(children)==3:
            a,b,c = children
            value = '('+a+')_('+b+')^('+c+')'
        elif name == 'msqrt' and children:
            value = 'sqrt('+''.join(children)+')'
        elif name in ATOMS | {'math','mrow','semantics'}:
            value = ''.join(children)
        else:
            self.invalid = True
            value = ''
        if len(value)>400:
            self.invalid = True
            value = ''
        if self.stack:
            self.stack[-1][1].append(value)
        elif name == 'math' and not self.invalid and '=' in value and value not in self.results and len(self.results)<LIMIT:
            self.results.append(value)


def inspect_equations(section, raw):
    if section not in SECTIONS or not isinstance(raw,bytes) or len(raw)>MAX_BYTES:
        raise ValueError('invalid source or document size')
    parser = MathCandidates()
    parser.feed(raw.decode('utf-8', errors='strict'))
    parser.close()
    return {'section':section,'url':BASE+SECTIONS[section][0],
            'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),
            'equation_candidates':parser.results,
            'status':'review_required' if parser.results else 'no_equations_found',
            'license_reference':LICENSE_URL,'license_review_required':True,
            'scientific_review_completed':False,'training_authorized':False,
            'promotion_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('section',choices=sorted(SECTIONS))
    p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    result=inspect_equations(a.section,download(a.section)) if a.execute else {
        'url':BASE+SECTIONS[a.section][0],'status':'dry_run',
        'training_authorized':False,'promotion_authorized':False}
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
