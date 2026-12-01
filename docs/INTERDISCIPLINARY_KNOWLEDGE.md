# Interdisciplinary knowledge-first architecture

Issue #7. Research-only extension of the original MAP expert registry. The existing Ollama/adapter experiments are retained as baselines; the new specialists do not require pretrained weights.

## Current prototype

- `examples/professions.json` references shared concept IDs in bounded local lesson catalogs; conflicting definitions are rejected.
- `map_core/profession_network.py` configures the existing Registry, trains each profession from scratch using the existing Student, saves separate curriculum/checkpoint pairs, restores them, and executes bounded structured collaboration plans.
- The chemistry curriculum references eight existing concepts. Mathematics references rectangular volume, linear equations, arithmetic mean, and the same first-order decay concept used by chemistry. Shared identity does not establish independent corroboration. Each checkpoint retains its own curriculum snapshot for reproducibility.
- The coordinator supports keyword routing, numerical agreement checks, abstention on conflicting solved outputs, and an unapproved gap proposal for unsolved requests. Explicit plans permit handoffs only through configured concept/field/unit links and preceding steps. No automatic plan generation, arbitrary execution, automatic promotion, or unreviewed training.
- A scientific source reference is not scientific verification. Mathematics lessons are hand-authored and await source review. The models are small softmax concept selectors with deterministic arithmetic, not general-purpose language models.

## Reproduction

From repository root, in Python 3.12:
```sh
python -m unittest discover -s tests -p test_profession_network.py -v
python -m map_core.profession_network
```
The command creates private, separately versioned local_runs/professions-* artifacts; it does not overwrite a prior model. Keep all local_runs artifacts out of Git.

Actual isolated local experiment: 12/12 tests passed. Two independent scratch-trained models, chemistry 560 parameters and mathematics 176, 11 distinct concepts and 12 curriculum references. Geometry calculates 30 mL from dimensions 2, 3 and 5 cm; chemistry combines that value with 81 g mass to produce 2.7 g/mL. Four mathematics development prompts also passed in the test suite. Exact Git blobs checked against the local executed files: module 7f60fa3ec46c58eefc63d2cb8dd0adc7c744ae07; tests 1c1b70d9c45651b19880552ef8b55fb3fad5f1d8; mathematics lessons 8c8afc6e84f371bed05f047b7e9cd9c035e36119; profession configuration 4ce8089e16682dedc34cc127f76cd9f6d8b624d9; example plan 8de0791733fe993b1f4d8a0d76d5367981d472db. These public development fixtures do not measure independent competency, generalization beyond the tested wording, or advantage over a deterministic single-model baseline. Full repository integration and CI remain pending on this branch.

## Required next work, in dependency order

1. Run full tests and coverage, inspect CI, address any earlier provider-accounting regressions; keep original baseline intact.
2. Generalize source acquisition to reviewed per-profession manifests and content-addressed source metadata. Distinguish raw source identity, evidence relevance, scientific review and legal permission. Do not turn equation candidates directly into training data.
3. Introduce typed, source-backed knowledge records for definitions, conditional rules, empirical claims, procedures and algorithms, with versioned schemas and verification policies. Persistent shared knowledge graph, deduplicated storage and explicit concept links.
4. Add independent profession exams and frozen cross-disciplinary exams with numerical, conceptual, insufficient-information, adversarial and conflicting-evidence cases; compare against rule-only and established-model baselines with matched data/compute, multiple seeds and uncertainty. Keep protected exams isolated.
5. Build a coordinator that can propose bounded typed plans from natural language, validate dimensions and assumptions, request independent reviews, detect and resolve disagreements and report unresolved questions. Measure value versus direct retrieval and deterministic solvers.
6. Extend mathematics curriculum and source review; introduce physics next, followed by engineering, computer science, biology and other professions when source, data type and evaluation gates permit. High-stakes domains require stronger verification and must not claim licensed professional competency.
7. Develop small train-from-scratch language models, independent education, gap clustering, specialist creation, split/merge/retirement candidates, controlled overlap and knowledge-recovery experiments. Require independent evaluation, resource budgets, rejection of regressions and rollback; never allow candidate agents to modify the evaluation/promotion controls.
8. Unify local one-command workflows and machine-readable results, then implement bounded scheduling, distributed workers and unattended testing on the actual user-authorized hardware. No paid compute, remote access or infrastructure changes without authorization and capability.

The original master checklist remains authoritative; prototypes do not close broad requirements. Maintain separate research and production versions and preserve the original MAP research hypotheses.
