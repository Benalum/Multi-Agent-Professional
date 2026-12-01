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

## Data-driven education prototype
User logs at 8283479 confirmed 21/21 knowledge-first tests in 0.031s on macOS; three supported text questions correct, unsupported quantum entanglement question abstained. New independent lesson_engine.py loads 2–16 declarative lessons, with original synthetic phrases, bounded canonical fields, assumptions, source metadata and expression trees restricted to add/sub/mul/div/exp. A scratch-trained softmax router is rebuilt from the supplied lessons at startup. New concepts can be added without modifying solver source when expressible in the supported operations. This is not automatic literature extraction or verification. Source claims are untrusted metadata; hand-authored lessons require independent review. No unit inference, persistent checkpoint, cross-equation planning, or production promotion. The existing text interface remains separate.

Actual isolated sandbox execution: 10/10 lesson-engine tests passed in 0.016s; three CLI examples using the shipped catalog returned density 2.7 g/mL, moles 2.0 mol, Gibbs -10.0 kJ/mol. First combined CLI command timed out after its first successful result; remaining two were rerun successfully. Exact tested Git blobs e44b72cd502b2ba8f5f58d84c2c5510379fe6244, 9ce39eaca62c5531dbedfcf10ade5f162f8be4b7 and 8c5f654e52353f43f69a736f1c16ca0f5944aa84 were verified after upload. Full repository suite not executed. Numerical bounds and input format deliberately restricted; a malicious or mistaken lesson can still supply a false equation, so only reviewed local lessons should be used. No protected examination data used.

```sh
python -m unittest discover -s tests -p test_lesson_engine.py -v
python -m map_core.lesson_engine --lessons examples/chemistry_lessons.json --question 'Determine material density from mass and volume' --values '{"mass_g":81,"volume_ml":30}'
```

## Persistent education checkpoints
User logs at f721773 confirm 10/10 lesson tests (0.006s) and density 2.7 g/mL and moles 2.0 mol on MacBook. Together with prior logs, 31 knowledge-first tests passed on user hardware. Added lesson_checkpoint.py with non-overwriting publication of complete JSON checkpoints, SHA-256 curriculum and payload fingerprints, vocabulary/weight shape validation and restoration without SGD. Save separate versions to retain rollback options. Checkpoints are not authenticated; a malicious author can recompute hashes. Keep the matching curriculum with each checkpoint. Retraining after curriculum changes is still full scratch training, not incremental learning. No production approval.
Actual local combined isolated execution: 39/39 tests passed in 0.232s (21 prior knowledge, 10 lesson, 8 checkpoint); source hashes of existing modules, tests and catalog matched prior verified GitHub blobs. New source hashes c6a4929a4b6872591b60c2c2ebfd14d84992f062 and 1ee5441b814026f761c475851a7cdefcef808908 verified after upload. CLI saved 78 parameters in 2069 bytes for the three-lesson catalog; restoration returned 2.7 g/mL. Full repository tests and CI not executed. The checksum detects accidental modification, not an attacker with write access; storage requires local filesystem hard-link support.

```sh
mkdir -p local_models
python -m map_core.lesson_checkpoint train --lessons examples/chemistry_lessons.json --checkpoint local_models/chemistry-v1.json
python -m map_core.lesson_checkpoint ask --lessons examples/chemistry_lessons.json --checkpoint local_models/chemistry-v1.json --question 'Determine material density from mass and volume' --values '{"mass_g":81,"volume_ml":30}'
```

## Curriculum expansion and development retention check
User logs at 5081801 confirm 18/18 lesson/checkpoint tests (0.030s), 78 parameters, 2069-byte checkpoint, curriculum digest a161e675bf4bd7555ddf9edaa40f3192f072e9beeaf0f25cb812df3e61e51b9a, and restored density 2.7 g/mL. Cumulative 39 knowledge-first tests verified by user logs across revisions.
Added a separate five-lesson curriculum (original three lessons unchanged, ideal gas and first-order decay added), a 12-case public development exam, and checkpoint-to-checkpoint comparison. Actual sandbox execution: 45/45 isolated knowledge-first tests passed in 0.186s. Baseline 6/6 retained, 0/4 new, 2/2 rejection; candidate 6/6 retained, 4/4 new, 2/2 rejection. No previously correct items lost. V2 has 215 weights including biases, checkpoint 5042 bytes. Exam digest 139e52e6d98c0ac96ed4cabdea1b42fb92c73b61939281a35147a20fda5131d0. Exact tested blobs verified after upload: module 5d4d1b2d2227359a11a9e8dbfb23ef597eb690d1, tests 6a942f8ee696f03532442dcf8abf363d38a75628, curriculum 1ee42ec54fe50ece5119b6291c8f3defc07190c7, exam a50922e44e9bb421698a15ff0ebae0ff2eb8a0d3. Full repository/CI not run. No pretrained weights, no incremental training, no independent literature review, no protected evaluation. Exact normalized training-phrase overlap is rejected, but semantic leakage is not ruled out; hand-authored public cases are development checks only. Scoring checks concept, numerical value, unit and expected abstention. Structured field names still help disambiguate tasks. No automatic promotion.

## Source-referenced eight-concept curriculum
User logs at 5f92795 confirm 24/24 lesson tests in 0.039s, V2 checkpoint 215 parameters / 5042 bytes, and V1/V2 development comparison 8/12 versus 12/12, with six prior cases retained, four new solved and two correct abstentions. Cumulative knowledge-first tests verified across user runs: 45.
Created chemistry_lessons_v3.json as a new version (V1/V2 files unchanged). Existing five equations referenced to OpenStax Chemistry 2e sections 1.4, 3.1, 16.4, 9.2, 12.4; added molarity (3.3), sensible heat (5.2), and first-order half-life (12.4). Original training phrases and expression trees manually prepared; source links reviewed for relevant scientific relationships, not automated extraction or independent human approval. Existing gas constant rounded as before. New public 20-case development exam includes ten prior numerical items, six new numerical items, and four rejection cases. A standalone Python reconstruction of the existing SGD routing logic, with the same 27 phrases, seed 17 and 120 epochs, selected all 16 intended concepts (560 parameters). This is a routing-only check, not a full repository execution, end-to-end checkpoint comparison, or independent competency result. Direct git ls-remote failed DNS in the sandbox. Full V3 exam and tests pending user execution. Signed heat change specified before evaluation; do not tune against protected exams. No promotion. Preserve prior checkpoint and matching curriculum.

## V3 local validation and source intake
User terminal logs at 37029f6 confirm V3 560 parameters, 12414-byte checkpoint, curriculum SHA256 1c2502dd174f0cc0798923e73d8a021658df3df623bb26cd075ff9010ac76b56. Exam SHA256 f6606241c61ff521b63dfed466d5e637f1b1e40e999834990b65fc7396357abe: V2 14/20, V3 20/20; retention 10/10, new 6/6, rejection 4/4, no lost correct answers. Public development evidence only, no promotion. Added source_intake.py: dry-run by default, explicit execution, three fixed OpenStax Chemistry 2e section URLs, no redirects/proxies, 4 MB response bound, 20-second socket timeout (not a hard wall-clock limit), strict UTF-8 HTML, SHA-256 fingerprint and short paragraph keyword excerpts. No arbitrary code execution, automatic lesson generation, training authorization or claim verification. Current OpenStax preface identifies CC BY-NC-SA 4.0; inspect current license and any third-party exceptions before reuse. Keep intake reports local; do not assume commercial training or redistribution rights. Raw source is discarded; hash refers to downloaded HTML, not normalized text. Keyword matches are untrusted evidence and may be irrelevant. Six isolated tests passed in 0.022s on Python 3.13, dry-run succeeded; uploaded blobs matched actual tested sources (619291d7b7974007a6a6b02363aef26eeb28089c and 855e0a8600870176f161b888789edf481a68ee35). Live intake attempted in sandbox and failed DNS resolution; no actual downloader success established. Full repository suite pending. 

```sh
python -m unittest discover -s tests -p test_source_intake.py -v
python -m map_core.source_intake molarity
mkdir -p local_sources
python -m map_core.source_intake molarity --execute > local_sources/molarity.json
```
