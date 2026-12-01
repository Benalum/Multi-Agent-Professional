import argparse
import json
from dataclasses import asdict
from . import Network
from .chemistry import chemistry_registry
from .ollama import OllamaProvider

def main():
    parser = argparse.ArgumentParser(description='Unverified local chemistry network')
    parser.add_argument('--model', required=True)
    parser.add_argument('--port', type=int, default=11434)
    parser.add_argument('question')
    args = parser.parse_args()
    result = Network(chemistry_registry(), OllamaProvider(args.model, args.port)).ask(args.question)
    print(json.dumps(asdict(result), indent=2))
    return 1 if result.status == 'abstain' else 0

if __name__ == '__main__':
    raise SystemExit(main())
