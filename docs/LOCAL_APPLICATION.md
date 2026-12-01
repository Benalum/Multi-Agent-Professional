# Local MAP research application

## Run locally

From the repository root, using Python 3.12 or later (the existing Mac virtual environment is sufficient):

```sh
python -m map_core.local_app --root local_runs/app ask "Find density from sample mass and volume" --values '{"mass_g":81,"volume_ml":30}'
python -m map_core.local_app --root local_runs/app ask "How does classical conditioning associate stimuli?"
python -m map_core.local_app --root local_runs/app ask "Explain neuroscience and synaptic transmission"
python -m map_core.local_app --root local_runs/app status
python -m map_core.local_app --root local_runs/app cycle
```

The default application is a research-only numerical and definition selector. No clinical advice, unrestricted language generation or production-certified answer. Numerical input quantities must be supplied explicitly in curriculum units; a keyword match does not establish understanding. Missing expertise produces a research request; an unsupported question is never replaced with an invented professional. Available models are immutable curriculum-bound checkpoints. The application uses one persistent local workspace; avoid concurrent cycles in the same workspace until job leasing is implemented.

Add `--discover` to the cycle command to execute at most two missing-profession OpenAlex metadata discovery jobs with subprocess timeouts. Prior successful job reports are restored. No paper download or training from these reports. An individual failed/deferred job is visible in discovery_jobs; research_cycle_complete describes execution of the cycle, not the success of every education job. A failed discovery is eligible for a future explicit cycle retry. The source archive is separately opt-in. Keep all research content and checkpoints in local_runs.

## Expansion

An optional trusted development catalog (eight concepts across four definition roles) can recruit biology and neuroscience on demand, retaining identical original psychology model versions:

```sh
python -m map_core.local_app --root local_runs/app --catalog examples/expanded_definitions.json ask "Explain neuroscience and synaptic transmission"
python -m map_core.local_app --root local_runs/app --catalog examples/expanded_definitions.json cycle
```

The added concepts are original instructional fixtures referencing OpenStax Biology 2e 35.1 and 35.2, not downloaded or independently approved curricula. Taxonomy and curriculum packages can be edited in a separate trusted examples directory selected by --examples. For new definition roles provide definition_exam_<role>.json; for numerical roles provide numerical_exam_<role>.json. Missing exams are reported as exam_required. The original psychology revision experiment runs only with the default catalog; arbitrary revised curricula do not automatically train or promote. A new profession outside the finite taxonomy still requires a proposed/validated taxonomy extension; no automatic ontology discovery yet.

## Self-assessment

A cycle audits every configured numerical professional against public concept coverage and rejection cases and a unique-field-only calculation baseline. Existing definition specialists get restore-only public benchmarks against lexical retrieval, then aggregate feedback. With the default psychology curriculum, a separate prewritten revision is trained and tested against the original and additional challenge sets; both previously failed revision experiments are retained, not promoted. These are public development fixtures. No protected competency certification, no automatic curriculum generation from acquired sources, and no production model activation. A perfect score is only further_review_required.

## Single acceptance command (development milestone)

```sh
python -m map_core.app_acceptance
```

Optional --discover additionally exercises live OpenAlex discovery. Creates an isolated workspace under local_runs/acceptance-*, runs the full software suite, exercises the real application across fresh processes, verifies numerical and definition checkpoint reuse, missing/unknown questions, self-assessment, preservation of baseline weights, and expansion followed by assessment of both new roles. Returns research_application_checks_passed or acceptance_attention_required. All logs are local. This command verifies software behavior, not scientific truth or professional qualification.

## Release criteria still outstanding

- [x] Persistent question interface, deterministic routing and research-only answers on supported starter questions.
- [x] On-demand recruitment with parent requests; restart-safe numerical and definition checkpoints.
- [x] Configurable curriculum expansion exercised for biology/neuroscience.
- [x] Bounded missing-specialty literature discovery and reuse of persisted successful reports; live provider separately verified on Mac at 76f049e.
- [x] Public numerical and definition audits, explicit feedback and preserved baseline/rejected revision.
- [ ] Automated source-to-curriculum conversion with authenticated scientific/rights review; no training on unreviewed material.
- [ ] Safe automatic taxonomy extension and general language understanding beyond keyword/concept selection.
- [ ] Durable job lifecycle, lease/restart recovery, global compute/storage quotas and unattended bounded scheduling.
- [ ] Independent protected competency tests, comparison with stronger baselines and credible improvement on previously unseen questions.
- [ ] Validated model activation/rollback, general-purpose local interface, multi-discipline planning and deployment.
- [ ] Original master checklist, distributed hardware and extended unattended validation.

The research application is not the completed general-purpose MAP product. Do not claim production readiness or ask for repeated hardware validation until the outstanding release criteria are met or a genuine hardware-dependent blocker requires user action.
