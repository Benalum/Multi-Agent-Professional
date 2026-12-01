"""Plan bounded research work from historical gaps, without executing or approving it."""
import argparse
import json
from pathlib import Path
from .lesson_checkpoint import digest
from .profession_discovery import load_taxonomy
from .profession_gaps import GapStore
from .profession_network import identifier
from .source_manifest import load_manifest


def plan(store, taxonomy_path, manifest_path, candidates=(), max_jobs=12):
    if type(max_jobs) is not int or not 1 <= max_jobs <= 32:
        raise ValueError('invalid job budget')
    if not isinstance(candidates, (list, tuple, set)) or any(not identifier(n) for n in candidates):
        raise ValueError('invalid candidate list')
    nodes = load_taxonomy(taxonomy_path)
    sources = load_manifest(manifest_path)
    version = digest(nodes)
    # A bounded list of historical observations, not a live competency assessment.
    rows = store.priorities(version, limit=128)['historical_gaps']
    demand = {}
    unknown = 0
    for row in rows:
        name = row['profession']
        if name == 'unclassified':
            unknown = row['distinct_requests']
        elif name in nodes:
            demand[name] = max(demand.get(name, 0), row['distinct_requests'])
    ordered = []
    def include(name):
        if name in ordered:
            return
        for parent in nodes[name]['parents']:
            include(parent)
        ordered.append(name)
    for name in sorted(demand, key=lambda n: (-demand[n], n)):
        include(name)
    jobs = []
    for name in ordered[:max_jobs]:
        node = nodes[name]
        source_ids = sorted(s for s, spec in sources.items() if name in spec['professions'])
        if node['role'] == 'coordinator':
            action = 'design_coordinator'
        elif name in candidates:
            action = 'evaluate_research_candidate'
        elif source_ids:
            action = 'acquire_and_review_sources'
        else:
            action = 'discover_academic_sources'
        binding = {'taxonomy_sha256': version, 'profession': name, 'action': action,
                   'source_specs': {s: digest(sources[s]) for s in source_ids}}
        jobs.append({'job_id': digest(binding), **binding, 'historical_demand': demand.get(name, 0),
                     'parents': list(node['parents']), 'source_candidates': source_ids,
                     'search_terms': list(node['terms']) if action == 'discover_academic_sources' else [],
                     'activation_prerequisites': list(node['parents']),
                     'status': 'proposed', 'execution_authorized': False})
    return {'taxonomy_sha256': version, 'jobs': jobs, 'deferred': ordered[max_jobs:],
            'unclassified_requests': unknown, 'historical_rows_considered': len(rows),
            'history_may_be_truncated': len(rows) == 128,
            'training_authorized': False, 'promotion_authorized': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--database', default='local_runs/profession_gaps.sqlite')
    p.add_argument('--taxonomy', default='examples/profession_taxonomy.json')
    p.add_argument('--manifest', default='examples/expansion_sources.json')
    p.add_argument('--candidate', action='append', default=[])
    p.add_argument('--max-jobs', type=int, default=12)
    a = p.parse_args()
    if not Path(a.database).is_file():
        p.error('gap database does not exist; run recruitment first')
    print(json.dumps(plan(GapStore(a.database), a.taxonomy, a.manifest, a.candidate, a.max_jobs), indent=2))


if __name__ == '__main__': main()
