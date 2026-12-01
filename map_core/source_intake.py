"""Bounded, opt-in textbook intake. Evidence is not training authorization."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

BASE = 'https://openstax.org/books/chemistry-2e/pages/'
SECTIONS = {'density': ('1-4-measurements', 'density'),
            'moles': ('3-1-formula-mass-and-the-mole-concept', 'molar mass'),
            'gibbs': ('16-4-free-energy', 'free energy'),
            'ideal_gas': ('9-2-relating-pressure-volume-amount-and-temperature-the-ideal-gas-law', 'ideal gas'),
            'molarity': ('3-3-molarity', 'molarity'),
            'calorimetry': ('5-2-calorimetry', 'specific heat'),
            'half_life': ('12-4-integrated-rate-laws', 'half-life')}
LICENSE_URL = BASE+'preface'
MAX_BYTES = 4_000_000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = None
        self.paragraphs = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'template'):
            self.hidden += 1
        if tag == 'p' and not self.hidden:
            self.parts = []

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'template') and self.hidden:
            self.hidden -= 1
        if tag == 'p' and self.parts is not None and not self.hidden:
            self.paragraphs.append(' '.join(''.join(self.parts).split()))
            self.parts = None

    def handle_data(self, data):
        if self.parts is not None and not self.hidden:
            self.parts.append(data)


def inspect(section, raw):
    if section not in SECTIONS:
        raise ValueError('unknown section')
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError('invalid or oversized document')
    slug, marker = SECTIONS[section]
    parser = Paragraphs()
    parser.feed(raw.decode('utf-8', errors='strict'))
    parser.close()
    matches = []
    for paragraph in parser.paragraphs:
        if marker in paragraph.casefold():
            words = paragraph.split()
            # Keep a short excerpt centered near the first matching word.
            start = next((i for i,w in enumerate(words) if marker.split()[0] in w.casefold()), 0)
            excerpt = ' '.join(words[max(0,start-3):max(0,start-3)+18])
            if excerpt not in matches:
                matches.append(excerpt)
            if len(matches) == 3:
                break
    return {'section': section, 'url': BASE+slug,
            'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw),
            'observed_at': datetime.now(timezone.utc).isoformat(),
            'license_reference': LICENSE_URL, 'license_review_required': True,
            'candidate_excerpts': matches,
            'status': 'review_required' if matches else 'no_evidence_found',
            'training_authorized': False, 'promotion_authorized': False}


def download(section, *, opener=None):
    if section not in SECTIONS:
        raise ValueError('unknown section')
    url = BASE+SECTIONS[section][0]
    if opener is None:
        opener = build_opener(ProxyHandler({}), NoRedirect())
    req = Request(url, headers={'User-Agent': 'MAP-research/0.1',
                               'Accept': 'text/html', 'Accept-Encoding': 'identity'})
    with opener.open(req, timeout=20) as response:
        if response.geturl() != url or response.headers.get_content_type() != 'text/html':
            raise ValueError('unexpected source response')
        if response.headers.get('Content-Encoding', 'identity').lower() != 'identity':
            raise ValueError('unsupported encoding')
        raw = response.read(MAX_BYTES+1)
    if len(raw) > MAX_BYTES:
        raise ValueError('oversized document')
    return raw


def acquire(section, *, opener=None):
    return inspect(section, download(section, opener=opener))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('section', choices=sorted(SECTIONS))
    p.add_argument('--execute', action='store_true')
    a = p.parse_args()
    report = acquire(a.section) if a.execute else {
        'url': BASE+SECTIONS[a.section][0], 'max_bytes': MAX_BYTES,
        'timeout_seconds': 20, 'training_authorized': False,
        'status': 'dry_run'}
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()
