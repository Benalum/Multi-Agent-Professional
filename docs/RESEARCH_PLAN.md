# Architecture and research protocol

User/API -> general coordinator -> domain generalists -> specialist graph (chemistry, physics, biology; chemistry first). Specialists independently reason, exchange structured messages and request help. Evidence engine checks claims against sources; librarian acquires literature; education manager trains adapters; independent evaluation lab tests candidates; evolution engine proposes create/split/merge/retrain/retire/rewire changes and feeds approved versions back to coordinator. Use separate research and production environments.

Python modular architecture; provider interfaces for Ollama, MLX and other backends. Shared base weights and LoRA adapters. Persistent source metadata (DOI, URL, license, hash, concepts, training status, version), transcripts, replay material, approved checkpoints. Temporary full text can be deleted when legally and scientifically appropriate; weights are not a lossless database, and sources may disappear. Retrieval remains available for exact claims. Never assume agreement implies truth.

## Proposed targets (not measured)
Core coverage >=90%; routing >=95%; classification >=95%; retention >=98% of previous accuracy; recovery >=80% of lost accuracy; relative hallucination reduction >=50%; relative model storage savings >=90% versus separate full models; specialized accuracy +5 percentage points; provenance 100%; critical tests 100%; unattended test 168 hours; unvalidated production updates zero. Establish baselines and pre-register definitions before experiments. Recovery = (collaborative accuracy - degraded accuracy)/(original accuracy - degraded accuracy), undefined if no degradation. Report coverage alongside hallucination rate.

## Experiments
EXP-001 foundational model comparison; EXP-002 single vs specialists; EXP-003 independent vs collaborative; EXP-004 population (1,4,7,13,25,49); EXP-005 hierarchy depth; EXP-006 overlap (0,10,25,50,75,100%); EXP-007 catastrophic forgetting; EXP-008 collaborative recovery vs retrieval; EXP-009 hallucination prevention; EXP-010 literature retention vs deletion; EXP-011 dynamic vs static architecture; EXP-012 automatic vs manual education; EXP-013 small vs large models; EXP-014 cross-disciplinary collaboration; EXP-015 long-term evolution.

Match data and compute budgets, compare single model, single RAG and repeated independent same-model calls. Use protected held-out exams, multiple seeds, statistical uncertainty, and machine-readable reports with configuration, model/dataset versions, results, resource use and failures. Optimize accuracy, retention, hallucinations, compute, storage and latency with normalized metrics and hard reliability gates. No automatic promotion without independent evaluation and rollback. All hypotheses remain unproven.

## Deployment and scope
Local-first, chemistry initially, Linux/macOS/Apple Silicon, Docker/Proxmox and AMD compatibility to be tested. Remote workers optional; enforce budgets and no paid compute without approval. Public repository must not contain credentials, private infrastructure details, restricted literature or model weights.
