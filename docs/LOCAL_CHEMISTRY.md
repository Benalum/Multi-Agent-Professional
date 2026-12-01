# Local chemistry prototype
Requires Python 3.10+ and a running local Ollama with an installed model.
Run: python -m map_core --model YOUR_INSTALLED_MODEL "Explain mole stoichiometry"
Run tests: python -m unittest discover -s tests -v
Seven prompt-defined roles share a base model. All competency scores are unmeasured.
Adapter requests num_predict and rejects missing or excessive reported output counts. This is not an independent tokenizer or a hard compute cap; server compliance is required. Socket timeout is not an end-to-end deadline. Context character limit is not a token limit. Local loopback only, proxies and redirects disabled. No actual model inference or training verified yet. Tests use mocked HTTP responses. No claim of scientific accuracy. 
