"""Extract bounded, non-executable MathML equation candidates for review."""
import argparse
import json
import hashlib
from collections import Counter
from html.parser import HTMLParser
from .source_intake import BASE, SECTIONS, MAX_BYTES, LICENSE_URL, download

LIMIT = 30
CONTAINERS = {'math','mrow','mfrac','msup','msub','msubsup','msqrt','semantics','mstyle','mpadded'}
ATOMS = {'mi','mn','mo','mtext'}


class MathCandidates(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = 0
        self.stack = []
        self.invalid = False
        self.results = []
        self.alternatives = []
        self.counts = Counter()
        self.unsupported = Counter()
        self.skip_annotation = 0
        self.tex_parts = None

    def alternative(self, kind, value):
        value = ' '.join(value.split())
        entry = {'format':kind,'text':value}
        if '=' in value and len(value)<=400 and entry not in self.alternatives and len(self.alternatives)<LIMIT:
            self.alternatives.append(entry)

    def handle_starttag(self, tag, attrs):
        tag = tag.split(':')[-1]
        attributes = dict(attrs)
        if tag == 'script' and not self.hidden and (attributes.get('type') or '').split(';')[0].strip().lower() == 'math/tex':
            self.counts['tex_scripts'] += 1
            self.tex_parts = []
        if tag in ('script','style','template'):
            self.hidden += 1
        if self.hidden:
            return
        if self.skip_annotation:
            self.skip_annotation += 1
            return
        if self.stack and tag in ('annotation','annotation-xml'):
            self.counts['annotations'] += 1
            self.skip_annotation = 1
            return
        if 'data-mathml' in attributes:
            self.counts['data_mathml_attributes'] += 1
        if tag == 'math' and not self.stack:
            self.counts['math_elements'] += 1
            self.invalid = False
            if attributes.get('alttext'):
                self.counts['math_alttext'] += 1
                self.alternative('math_alttext', attributes['alttext'])
        elif not self.stack:
            return
        if len(self.stack) >= 20:
            self.stack.clear()
            return
        if tag not in CONTAINERS | ATOMS | {'mspace'}:
            self.unsupported[tag] += 1
            self.invalid = True
        self.stack.append([tag, []])

    def handle_data(self, data):
        if self.tex_parts is not None:
            self.tex_parts.append(data)
        elif self.stack and not self.hidden and not self.skip_annotation:
            self.stack[-1][1].append(data)

    def handle_endtag(self, tag):
        tag = tag.split(':')[-1]
        if tag in ('script','style','template') and self.hidden:
            self.hidden -= 1
            if tag == 'script' and self.tex_parts is not None:
                self.alternative('tex', ''.join(self.tex_parts))
                self.tex_parts = None
            return
        if self.skip_annotation and not self.hidden:
            self.skip_annotation -= 1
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
        elif name == 'mspace' and not children:
            value = ''
        elif name in ATOMS | {'math','mrow','semantics','mstyle','mpadded'}:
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
            'alternate_candidates':parser.alternatives,
            'diagnostics':{'math_elements':parser.counts['math_elements'],
                           'annotations':parser.counts['annotations'],
                           'math_alttext':parser.counts['math_alttext'],
                           'tex_scripts':parser.counts['tex_scripts'],
                           'data_mathml_attributes':parser.counts['data_mathml_attributes'],
                           'unsupported_tags':dict(parser.unsupported.most_common(20))},
            'status':'review_required' if parser.results or parser.alternatives else 'no_equations_found',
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
