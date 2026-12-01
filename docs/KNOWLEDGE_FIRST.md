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

## Controlled text input
User subsequently confirmed the original demo 8/8 and all nine knowledge-first tests on macOS (0.020s), plus a manual Gibbs result of -10 kJ/mol. Added knowledge_text.py: bounded explicit target grammar, named quantities and case-sensitive unit conversion, duplicate/missing/extra field rejection, agreement check between grammar and trained router. No unrestricted language parsing. The grammar already identifies the concept, so a rule-only baseline may outperform or equal the neural classifier; no ML benefit is established. Units are limited to the documented spellings in FIELDS. Example:
```sh
python -m map_core.knowledge_text 'Calculate Gibbs free energy given enthalpy = -40 kJ/mol, entropy = -100 J/mol/K and temperature = 300 K.'
python -m unittest discover -s tests -p 'test_knowledge*.py' -v
```
Actual sandbox execution: 21/21 isolated tests passed in 0.073s. CLI returned -10.0 kJ/mol with canonical quantities. Final tested source blobs: a6f84080a15d7a3ee71af01ba8abfb7faadae3d0 (module), 72fd6cb09f435629e1249cb01bf1207c969bb368 (tests), both verified after upload. Original source and test blobs also verified. Full repo suite and CI not run here; new interface not yet tested on user hardware. No production promotion.
