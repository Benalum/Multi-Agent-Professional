import argparse
import json
from dataclasses import asdict
from . import Network, Expert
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
    parser.add_argument('--max-calls', type=int, default=7)
    parser.add_argument('--max-tokens', type=int, default=256)
    parser.add_argument('question')
    args = parser.parse_args()
    if args.max_calls < 1 or args.max_tokens < 1:
        parser.error('budgets must be positive')
    registry = chemistry_registry()
    registry.register(Expert('mathematics',frozenset({'optimization','equation','calculus','statistics','probability','algebra'})))
    if args.database:
        store = RegistryStore(args.database)
        loaded = store.load()
        if loaded.experts:
            registry = loaded
        else:
            store.save(registry)
    provider = OllamaProvider(args.model,args.port)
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
