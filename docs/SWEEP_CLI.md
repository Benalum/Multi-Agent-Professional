# Sweep command
Dry run: python -m map_core.sweep_cli --config config/limits.json --calls 1 3 7 --questions 100
Execution: python -m map_core.sweep_cli --config config/limits.json --calls 1 3 7 --exam /private/dev.json --model qwen3:8b --execute
Dry run never constructs a provider. Explicit execution uses actual exam length and preflight call bounds. New centralized settings sweep_total_calls and sweep_configurations retain previous defaults; ceilings are provisional. No hard wall-clock or total input-token budget. Four synthetic tests added; prior CI 46564824511 passed 124 tests. Live inference unverified.
