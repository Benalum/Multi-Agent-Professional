# Knowledge-first experiment (issue #5)

This isolated research branch preserves the existing Ollama baseline. A four-class bag-of-words softmax classifier is trained from randomly initialized weights by stochastic gradient descent using 16 original synthetic phrases, 180 epochs, seed 17. It learns equation routing, not language generation. The equation catalog and unit-aware solver are written in Python. No external models, packages, network, GPU or credentials are required.

Run with Python 3.12:
```sh
python -m map_core.knowledge_first
python -m unittest discover -s tests -p test_knowledge_first.py -v
python -m map_core.knowledge_first --question "gibbs free energy from entropy and enthalpy" --values '{"enthalpy_kj_mol":-40,"entropy_j_mol_k":-100,"temperature_k":300}'
```

## Evidence
Executed in a separate Python sandbox with the two exact source files (Git blobs 75a97a62ef9753473d0f82ece7cef2f78c4f9197 and cae874116fb21e391133da0552cc29811fd741d8). Nine tests passed in 0.047 seconds; demo returned 8/8 correct, 200 trainable parameters, 16 training phrases. The GitHub copies match the tested blob hashes. These are narrow synthetic development examples with distinct wording but shared vocabulary, not independent scientific competency evidence. No comparison with Gemma on the same tasks, no full repository test or CI confirmation, no MacBook run, no promotion.

## Limits
Canonical quantities must be supplied as a JSON object, not extracted from prose. Gibbs relation assumes the stated temperature and thermodynamic quantities for the process; dilution assumes conserved solute; ideal gas pressure assumes ideal gas behavior; first-order decay assumes constant rate and no replenishment. The formulas are elementary textbook relationships hand-coded here, not acquired from papers. The lexical classifier may misroute unfamiliar phrasing; its abstention threshold is not calibrated. A few positive and negative examples do not establish reliability. The model retrains on startup and has no checkpoint yet. No transformer, independently trained specialist network, automated literature acquisition, or protected evaluation is implemented by this experiment. Do not train on development or protected examination answers. Next: independent equation provenance, more diverse training, separate frozen test suite, rule-only baseline, natural-language quantity extraction, weight persistence and multi-step reasoning before larger neural architecture experiments.
