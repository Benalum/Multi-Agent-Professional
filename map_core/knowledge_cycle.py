"""Run one bounded local knowledge cycle; never approve new lessons or models."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from .source_intake import SECTIONS, download, inspect
from .source_equations import inspect_equations
from .source_review import review, read_report


def write_json(path, value):
    # Each run gets its own private directory, so no earlier reports are replaced.
    with path.open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2, ensure_ascii=False)
        f.write('\n')


def collect(section, directory):
    raw = download(section)
    evidence = inspect(section, raw)
    equations = inspect_equations(section, raw)
    if evidence['sha256'] != equations['sha256']:
        raise ValueError('source fingerprint mismatch')
    write_json(directory / (section+'.source.json'), evidence)
    write_json(directory / (section+'.equations.json'), equations)


def cycle(root, lessons, *, runner=subprocess.run):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='run-', dir=root))
    summary = {'started_at':datetime.now(timezone.utc).isoformat(),
               'directory':str(directory), 'sections':{}, 'training_authorized':False,
               'promotion_authorized':False}
    def finish(status):
        summary['status'] = status
        write_json(directory/'summary.json',summary)
        return summary
    with (directory/'tests.log').open('x') as log:
        try:
            result = runner([sys.executable,'-m','unittest','discover','-s','tests','-v'],
                            stdout=log,stderr=subprocess.STDOUT,timeout=120,check=False)
            summary['test_exit_code'] = result.returncode
        except subprocess.TimeoutExpired:
            return finish('tests_timed_out')
    if result.returncode != 0:
        return finish('tests_failed')
    reports = []
    for section in SECTIONS:
        # Separate process gives each source a hard elapsed-time limit, not just socket timeout.
        try:
            with (directory/(section+'.log')).open('x') as log:
                result = runner([sys.executable,'-m','map_core.knowledge_cycle','--worker',section,
                                 '--output',str(directory)],stdout=log,stderr=subprocess.STDOUT,
                                timeout=60,check=False)
            if result.returncode != 0:
                summary['sections'][section] = {'status':'failed','exit_code':result.returncode}
                continue
            source = directory/(section+'.source.json')
            equations = json.loads((directory/(section+'.equations.json')).read_text())
            evidence = read_report(source)
            if evidence['sha256'] != equations['sha256']:
                raise ValueError('source fingerprint mismatch')
            reports.append(source)
            summary['sections'][section] = {'status':equations['status'], 'sha256':equations['sha256'],
                    'equations':len(equations['equation_candidates']),
                    'alternates':len(equations.get('alternate_candidates',[]))}
        except subprocess.TimeoutExpired:
            summary['sections'][section] = {'status':'timed_out'}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            summary['sections'][section] = {'status':'invalid_report','error_type':type(exc).__name__}
    if reports:
        try:
            evidence = review(lessons,reports)
            write_json(directory/'evidence_index.json',evidence)
            summary['concepts_with_candidate_evidence'] = evidence['concepts_with_candidate_evidence']
        except (OSError, ValueError, KeyError, TypeError) as exc:
            summary['evidence_error_type'] = type(exc).__name__
            return finish('attention_required')
    else:
        summary['concepts_with_candidate_evidence'] = 0
    summary['equations_found'] = sum(s.get('equations',0)+s.get('alternates',0) for s in summary['sections'].values())
    return finish('review_required' if all(s['status']=='review_required' for s in summary['sections'].values()) and summary['concepts_with_candidate_evidence'] > 0 else 'attention_required')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--execute',action='store_true')
    p.add_argument('--output',default='local_runs')
    p.add_argument('--lessons',default='examples/chemistry_lessons_v3.json')
    p.add_argument('--worker',choices=sorted(SECTIONS),help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.worker:
        collect(a.worker,Path(a.output))
        return 0
    if not a.execute:
        print(json.dumps({'status':'dry_run','sections':list(SECTIONS),'output':a.output,
                         'training_authorized':False,'promotion_authorized':False},indent=2))
        return 0
    report = cycle(a.output,a.lessons)
    print(json.dumps(report,indent=2))
    return 0 if report['status']=='review_required' else 1


if __name__=='__main__': raise SystemExit(main())
