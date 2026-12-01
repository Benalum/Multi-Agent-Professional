"""Experimental declarative lessons and a scratch-trained concept router."""
import argparse
import json
import math
import random
import re
from pathlib import Path

OPS = {'add': 2, 'sub': 2, 'mul': 2, 'div': 2, 'exp': 1}


def number(x):
    if type(x) not in (int, float) or not -1e15 <= x <= 1e15:
        raise ValueError('invalid number or magnitude')
    return float(x)


def expression(node, values, depth=0):
    if depth > 12:
        raise ValueError('expression too deep')
    if isinstance(node, str):
        if node not in values:
            raise ValueError('unknown variable')
        return number(values[node])
    if type(node) in (int, float):
        return number(node)
    if not isinstance(node, list) or not node or not isinstance(node[0], str):
        raise ValueError('invalid expression')
    op = node[0]
    if op not in OPS or len(node) != OPS[op]+1:
        raise ValueError('unsupported operation or arity')
    a = [expression(n, values, depth+1) for n in node[1:]]
    try:
        if op == 'add': result = a[0]+a[1]
        elif op == 'sub': result = a[0]-a[1]
        elif op == 'mul': result = a[0]*a[1]
        elif op == 'div': result = a[0]/a[1]
        else: result = math.exp(a[0])
        return number(result)
    except (OverflowError, ZeroDivisionError) as exc:
        raise ValueError('undefined calculation') from exc


def words(text):
    return set(re.findall(r'[a-z]+', text.lower()))


def load(path):
    with Path(path).open('rb') as f:
        raw = f.read(65537)
    if len(raw)>65536:
        raise ValueError('lesson file too large')
    lessons = json.loads(raw)
    if not isinstance(lessons, list) or not 2<=len(lessons)<=16:
        raise ValueError('require 2 to 16 lessons')
    seen = set()
    for lesson in lessons:
        if not isinstance(lesson, dict) or set(lesson)!={'id','unit','source','assumptions','phrases','fields','expression'}:
            raise ValueError('invalid lesson schema')
        for key in ('id','unit','source','assumptions'):
            if not isinstance(lesson[key],str) or not 1<=len(lesson[key].strip())<=500:
                raise ValueError('invalid lesson metadata')
        if lesson['id'] in seen:
            raise ValueError('duplicate lesson')
        seen.add(lesson['id'])
        phrases = lesson['phrases']
        if not isinstance(phrases,list) or not 2<=len(phrases)<=20 or any(not isinstance(p,str) or not 1<=len(p)<=200 or not words(p) for p in phrases):
            raise ValueError('invalid training phrases')
        fields = lesson['fields']
        if not isinstance(fields,dict) or not 1<=len(fields)<=12:
            raise ValueError('invalid fields')
        for name, bounds in fields.items():
            if not re.fullmatch(r'[a-z][a-z0-9_]{0,63}',name) or not isinstance(bounds,list) or len(bounds)!=2 or number(bounds[0])>number(bounds[1]):
                raise ValueError('invalid field bounds')
        # Validate syntax without assuming a particular numerical input.
        def check(node, depth=0):
            if depth>12: raise ValueError('expression too deep')
            if isinstance(node,str):
                if node not in fields: raise ValueError('unknown variable')
            elif type(node) in (int,float): number(node)
            elif isinstance(node,list) and node and isinstance(node[0],str) and node[0] in OPS and len(node)==OPS[node[0]]+1:
                for child in node[1:]: check(child,depth+1)
            else: raise ValueError('unsupported operation or arity')
        check(lesson['expression'])
    return lessons


class Student:
    def __init__(self, lessons, epochs=120):
        if type(epochs) is not int or not 1<=epochs<=300:
            raise ValueError('invalid epoch budget')
        self.lessons = {l['id']:l for l in lessons}
        self.ids = sorted(self.lessons)
        vocab = sorted(set().union(*(words(p) for l in lessons for p in l['phrases'])))
        if len(vocab)>1000: raise ValueError('vocabulary budget exceeded')
        self.index = {w:i for i,w in enumerate(vocab)}
        rng = random.Random(17)
        self.weights = [[rng.uniform(-.01,.01) for _ in range(len(vocab)+1)] for _ in self.ids]
        examples = [(self.features(p),self.ids.index(l['id'])) for l in lessons for p in l['phrases']]
        for _ in range(epochs):
            rng.shuffle(examples)
            for features,target in examples:
                probs=self.probs(features)
                for j,row in enumerate(self.weights):
                    for i in features: row[i]-=.15*(probs[j]-(j==target))

    def features(self, text):
        return [self.index[w] for w in sorted(words(text)) if w in self.index]+[len(self.index)]

    def probs(self, features):
        scores=[sum(row[i] for i in features) for row in self.weights]
        ex=[math.exp(s-max(scores)) for s in scores]
        return [v/sum(ex) for v in ex]

    def answer(self, question, values):
        if not isinstance(question,str) or len(question)>2000:
            raise ValueError('invalid question')
        features=self.features(question)
        probs=self.probs(features)
        best=max(range(len(probs)),key=probs.__getitem__)
        if len(features)<3 or probs[best]<.8:
            return {'status':'abstain'}
        lesson=self.lessons[self.ids[best]]
        fields=lesson['fields']
        try:
            if not isinstance(values,dict) or set(values)!=set(fields): raise ValueError('field mismatch')
            if any(not bounds[0]<=number(values[k])<=bounds[1] for k,bounds in fields.items()): raise ValueError('out of range')
            result=expression(lesson['expression'],values)
        except ValueError as exc:
            return {'status':'abstain','reason':str(exc)}
        return {'status':'solved','concept':lesson['id'],'value':result,'unit':lesson['unit'],
                'source':lesson['source'],'assumptions':lesson['assumptions'], 'promotion_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lessons',required=True)
    p.add_argument('--question',required=True)
    p.add_argument('--values',required=True)
    a=p.parse_args()
    result=Student(load(a.lessons)).answer(a.question,json.loads(a.values))
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='solved' else 1

if __name__=='__main__': raise SystemExit(main())
