# CLAUDE.md

## Project

Python 3.11+ eval harness for coding agents. No framework dependencies beyond `pydantic`, `rich`, and `pyyaml`.

**Core modules:**

| File | Purpose |
|---|---|
| `src/harness.py` | `EvalHarness`, `EvalScenario`, `EvalResult` — orchestration and data model |
| `src/scorer.py` | `Scorer`, `Rubric` — criterion scoring and weighted aggregation |
| `src/runner.py` | `Runner` — agent backend adapter (wraps the agent being evaluated) |
| `scenarios/` | YAML scenario fixtures (read-only during runs) |
| `tests/` | pytest test suite |
| `examples/` | Runnable example scripts |

## Commands

```bash
python -m pytest tests/           # Run tests
python examples/run_eval.py       # Run example eval
python -m pytest -v               # Verbose test output
```

## Adding a scenario

1. Create a YAML file in `scenarios/` following the schema in `scenarios/basic_file_ops.yaml`
2. Required fields: `id`, `version`, `description`, `task`, `context.files`, `expected_outputs`, `scoring`
3. Scoring must define criteria with weights that sum to `1.0`
4. Tag the scenario with relevant categories

Example skeleton:

```yaml
id: my_scenario
version: "1.0"
description: "Short human-readable description"
tags: [category]
task: "Full self-contained task description for the agent."
context:
  files:
    path/to/file.py: |
      # file contents here
expected_outputs:
  path/to/file.py: |
    # expected contents
scoring:
  criteria:
    - name: correctness
      weight: 0.7
    - name: style
      weight: 0.3
```

## Adding a scorer

Extend `src/scorer.py`. Each criterion receives the agent output and expected output and returns a score in `[0.0, 1.0]`. The `Rubric` object holds criterion definitions and their weights.

All scoring should be deterministic where possible. LLM-as-judge scoring is opt-in and must be explicitly declared in the scenario's `scoring` block.

## Conventions

- Scenario `id` values must be unique and `snake_case`
- `EvalResult` must include `raw_score`, `weighted_score`, and a per-criterion breakdown
- Never modify scenario files during a run — they are read-only fixtures
- Scoring criteria cannot be removed from a published scenario (only added with compensating weight reductions)

## Agent notes

**Adding a new scenario:** Use `scenarios/basic_file_ops.yaml` as the reference format. Validate the YAML is well-formed before finishing.

**Debugging a failing eval:** Check `src/scorer.py` first — most failures are scoring logic errors, not agent behavior issues. Confirm weights sum to `1.0` and criterion names match between the scenario YAML and the scorer.
