"""Explicit local sweep execution; dry run is the default."""
import argparse
import json
from pathlib import Path
from .config import load_limits
from .evaluation import ExamItem
from .ollama import OllamaProvider
from .sweep import plan_sweep,run_sweep

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config')
    p.add_argument('--calls',nargs='+',type=int,required=True)
    p.add_argument('--questions',type=int)
    p.add_argument('--exam')
    p.add_argument('--model')
    p.add_argument('--port',type=int,default=11434)
    p.add_argument('--execute',action='store_true')
    a=p.parse_args(argv)
    settings=load_limits(a.config)
    if not a.execute:
        if a.questions is None: p.error('--questions required for dry run')
        result=plan_sweep(a.questions,a.calls,limits=settings)
    else:
        if not a.exam or not a.model: p.error('--exam and --model required for execution')
        with Path(a.exam).open('rb') as f: raw=f.read(settings['document_bytes']+1)
        if len(raw)>settings['document_bytes']: p.error('exam too large')
        items=[ExamItem(**item) for item in json.loads(raw)]
        plan_sweep(len(items),a.calls,limits=settings)
        provider=OllamaProvider(a.model,a.port,settings['timeout_seconds'],settings['max_context_chars'],settings['response_bytes'])
        result=run_sweep(items,provider,a.calls,model=a.model,limits=settings)
    print(json.dumps(result,indent=2))
    return 0

if __name__=='__main__': raise SystemExit(main())
