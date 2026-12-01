import argparse
import json
from dataclasses import asdict
from . import Network, Expert
from .config import load_limits
from .chemistry import chemistry_registry
from .ollama import OllamaProvider
from .storage import RegistryStore
from .collaboration import CollaborativeNetwork
from .hybrids import HybridNetwork
from .synthesis import synthesize

def main():
    parser = argparse.ArgumentParser(description='Unverified local professional network')
    parser.add_argument('--model', required=True)
    parser.add_argument('--port', type=int, default=11434)
    parser.add_argument('--mode', choices=['sequential','collaborative','hybrid'], default='collaborative')
    parser.add_argument('--database')
    parser.add_argument('--config')
    parser.add_argument('--max-calls', type=int)
    parser.add_argument('--max-tokens', type=int)
    parser.add_argument('question')
    args = parser.parse_args()
    try:
        limits = load_limits(args.config, {k:v for k,v in {'max_calls':args.max_calls,'max_tokens':args.max_tokens}.items() if v is not None})
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
    args.max_calls, args.max_tokens = limits['max_calls'], limits['max_tokens']
    registry = chemistry_registry()
    registry.register(Expert('mathematics',frozenset({'optimization','equation','calculus','statistics','probability','algebra'})))
    if args.database:
        store = RegistryStore(args.database)
        loaded = store.load()
        if loaded.experts:
            registry = loaded
        else:
            store.save(registry)
    provider = OllamaProvider(args.model,args.port,limits['timeout_seconds'],limits['max_context_chars'],limits['response_bytes'])
    if args.mode == 'sequential':
        result = Network(registry,provider,args.max_calls,args.max_tokens).ask(args.question)
    else:
        cls = HybridNetwork if args.mode == 'hybrid' else CollaborativeNetwork
        if args.max_calls == 1:
            result = cls(registry,provider,1,args.max_tokens).ask(args.question)
        else:
            result = synthesize(cls(registry,provider,args.max_calls-1,args.max_tokens),provider,args.question,args.max_tokens)
    print(json.dumps(asdict(result),indent=2))
    return 1 if result.status in ('abstain','synthesis_failed') else 0

if __name__ == '__main__':
    raise SystemExit(main())
