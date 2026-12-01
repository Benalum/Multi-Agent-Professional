"""Experimental chemistry model: trained router plus explicit unit-aware equations."""
import argparse
import json
import math
import random
import re

# Original synthetic training phrases; never read exam files during training.
TRAIN = {
    'gibbs': ('gibbs energy from enthalpy entropy temperature',
              'free energy change thermodynamic spontaneity',
              'calculate gibbs using entropy and enthalpy',
              'thermodynamic free energy at given temperature'),
    'dilution': ('dilution stock concentration initial volume final volume',
                 'dilute solution with solvent find molarity',
                 'calculate diluted concentration after adding solvent',
                 'stock solution dilution final molarity'),
    'ideal_gas': ('ideal gas pressure moles volume temperature',
                  'calculate gas pressure from amount and volume',
                  'ideal gas law find pressure',
                  'gas pressure in container at given temperature'),
    'first_order': ('first order decay remaining concentration time',
                    'exponential decay rate constant remaining fraction',
                    'first order kinetics remaining reactant after time',
                    'calculate fraction remaining from decay rate constant'),
}
# Canonical units are part of the input schema, not inferred from prose.
KNOWLEDGE = {
    'gibbs': ('delta_g = delta_h - T * delta_s / 1000',
              ('enthalpy_kj_mol', 'entropy_j_mol_k', 'temperature_k'), 'kJ/mol'),
    'dilution': ('C2 = C1 * V1 / V2',
                 ('initial_molarity', 'initial_volume_ml', 'final_volume_ml'), 'mol/L'),
    'ideal_gas': ('P = n * R * T / V; R = 0.083144626 L bar/(mol K)',
                  ('moles', 'temperature_k', 'volume_l'), 'bar'),
    'first_order': ('fraction = exp(-k * t)', ('rate_per_s', 'time_s'), 'fraction'),
}

def tokens(text):
    return set(re.findall(r'[a-z]+', text.lower()))

class Router:
    """Multiclass softmax network; random initialization, trained by SGD."""
    def __init__(self, seed=17, epochs=180):
        if type(epochs) is not int or not 1 <= epochs <= 1000:
            raise ValueError('epochs outside budget')
        self.labels = tuple(sorted(TRAIN))
        self.vocab = tuple(sorted(set().union(*(tokens(q) for qs in TRAIN.values() for q in qs))))
        self.index = {word: i for i, word in enumerate(self.vocab)}
        rng = random.Random(seed)
        self.weights = [[rng.uniform(-.01, .01) for _ in range(len(self.vocab)+1)] for _ in self.labels]
        examples = [(q, self.labels.index(label)) for label, qs in TRAIN.items() for q in qs]
        for _ in range(epochs):
            rng.shuffle(examples)
            for question, target in examples:
                features = self.features(question)
                probs = self.probabilities(features)
                for j, row in enumerate(self.weights):
                    gradient = .15 * (probs[j] - (j == target))
                    for i in features:
                        row[i] -= gradient
    @property
    def parameters(self):
        return len(self.labels)*(len(self.vocab)+1)
    def features(self, question):
        return [self.index[w] for w in sorted(tokens(question)) if w in self.index] + [len(self.vocab)]
    def probabilities(self, features):
        scores = [sum(row[i] for i in features) for row in self.weights]
        exp = [math.exp(s-max(scores)) for s in scores]
        return [v/sum(exp) for v in exp]
    def predict(self, question):
        if not isinstance(question, str) or len(question)>2000:
            raise ValueError('invalid question')
        features = self.features(question)
        probs = self.probabilities(features)
        best = max(range(len(probs)), key=probs.__getitem__)
        # Heuristic abstention, not calibrated uncertainty.
        return (self.labels[best] if len(features)>=3 and probs[best]>=.8 else None, probs[best])

def solve(label, values):
    equation, fields, unit = KNOWLEDGE[label]
    if not isinstance(values, dict) or set(values)!=set(fields):
        raise ValueError('required canonical fields: '+', '.join(fields))
    if any(type(v) not in (float,int) or abs(v)>1e12 or not math.isfinite(v) for v in values.values()):
        raise ValueError('invalid quantities')
    a = [values[k] for k in fields]
    if label == 'gibbs':
        if a[2]<=0: raise ValueError('temperature must be positive')
        result = a[0]-a[2]*a[1]/1000
    elif label == 'dilution':
        if a[0]<0 or not 0<a[1]<=a[2]: raise ValueError('invalid dilution')
        result = a[0]*a[1]/a[2]
    elif label == 'ideal_gas':
        if a[0]<0 or a[1]<=0 or a[2]<=0: raise ValueError('invalid gas state')
        result = a[0]*.083144626*a[1]/a[2]
    else:
        if min(a)<0: raise ValueError('invalid decay')
        result = math.exp(-a[0]*a[1])
    if not math.isfinite(result): raise ValueError('nonfinite result')
    return {'value':result,'unit':unit,'equation':equation}

def answer(router, question, values):
    label, confidence = router.predict(question)
    result = {'status':'abstain','concept':label,'routing_score':confidence}
    if label is not None:
        try: result.update(solve(label,values),status='solved')
        except ValueError: result['status']='invalid_quantities'
    return result

# Small synthetic development set. Never used by Router training.
DEVELOPMENT = (
    ('gibbs','enthalpy and entropy: determine gibbs free energy',
     {'enthalpy_kj_mol':-25,'entropy_j_mol_k':-50,'temperature_k':400},-5),
    ('gibbs','thermodynamic spontaneity: free energy change',
     {'enthalpy_kj_mol':30,'entropy_j_mol_k':100,'temperature_k':400},-10),
    ('dilution','find final molarity of diluted stock solution',
     {'initial_molarity':2,'initial_volume_ml':25,'final_volume_ml':100},.5),
    ('dilution','solvent dilution: initial concentration to final volume',
     {'initial_molarity':.9,'initial_volume_ml':20,'final_volume_ml':60},.3),
    ('ideal_gas','find pressure using ideal gas law in container',
     {'moles':1,'temperature_k':300,'volume_l':10},2.49433878),
    ('ideal_gas','gas pressure given moles and volume',
     {'moles':2,'temperature_k':250,'volume_l':5},8.3144626),
    ('first_order','remaining fraction after exponential decay time',
     {'rate_per_s':.1,'time_s':10},.36787944117144233),
    ('first_order','first order kinetics: fraction remaining',
     {'rate_per_s':.2,'time_s':0},1),
)

def demo(router):
    rows=[]
    for label, question, values, expected in DEVELOPMENT:
        r=answer(router,question,values)
        rows.append({'question':question,'expected_concept':label,'expected_value':expected,
                     **r,'correct':r['concept']==label and r['status']=='solved' and math.isclose(r['value'],expected,rel_tol=1e-8,abs_tol=1e-9)})
    return {'training_examples':sum(map(len,TRAIN.values())), 'parameters':router.parameters,
            'development_cases':len(rows),'correct':sum(r['correct'] for r in rows),
            'pretrained_weights':False,'promotion_authorized':False,'results':rows}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--question')
    parser.add_argument('--values',help='JSON object with canonical quantities')
    parser.add_argument('--epochs',type=int,default=180)
    args=parser.parse_args()
    if (args.question is None)!=(args.values is None): parser.error('question and values required together')
    router=Router(epochs=args.epochs)
    print(json.dumps(demo(router) if args.question is None else answer(router,args.question,json.loads(args.values)),indent=2))

if __name__=='__main__': main()
