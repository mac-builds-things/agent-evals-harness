# AGENTS.md

## What this repo does

`agent-evals-harness` is a Python evaluation framework for measuring coding agent performance. It runs an agent against a set of YAML scenario fixtures, scores the outputs against expected results, and produces structured `EvalResult` reports.

## Key directories

```
src/
  harness.py       # EvalHarness, EvalScenario, EvalResult — core orchestration
  scorer.py        # Scorer, Rubric — criterion scoring and weighted aggregation
  runner.py        # Runner — adapter that wraps the agent backend being evaluated
scenarios/         # YAML scenario fixtures (read-only; never modified during a run)
tests/             # pytest test suite — run this before making any changes
examples/          # Runnable example scripts showing harness usage
```

## Before making changes

Always run the test suite first to establish a baseline:

```bash
python -m pytest tests/
```

All tests must pass before and after your changes.

## Scenario structure

Scenarios are YAML files in `scenarios/`. Every scenario must have these fields:

| Field | Type | Description |
|---|---|---|
| `id` | string | Unique `snake_case` identifier — **immutable once published** |
| `version` | string | Semver string, e.g. `"1.0"` |
| `description` | string | Short human-readable summary |
| `task` | string | Full self-contained task description for the agent |
| `context.files` | map | Files provided to the agent as context (path → content) |
| `expected_outputs` | map | Files the agent is expected to produce or modify (path → content) |
| `scoring` | object | Rubric definition (see below) |
| `tags` | list | Optional category labels |

The `task` field must be fully self-contained. Do not reference files or information the agent cannot see.

## Scoring rubric format

The `scoring` block defines a list of criteria with numeric weights. **Weights must sum to exactly `1.0`.**

```yaml
scoring:
  criteria:
    - name: correctness
      weight: 0.6
    - name: style
      weight: 0.4
```

Each criterion is evaluated by `src/scorer.py` and receives a score in `[0.0, 1.0]`. The final `weighted_score` is the dot product of scores and weights.

LLM-as-judge scoring is opt-in and must be explicitly declared per criterion.

## Important invariants

- **Scenario IDs are immutable.** Once a scenario is merged to `main`, its `id` must never change. You may rename the YAML file, but the `id` field stays the same.
- **Scoring criteria cannot be removed.** Once a criterion is published, it must remain. You may add new criteria (with compensating weight reductions) but removing existing ones breaks historical score comparisons.
- Scenario files are **read-only fixtures** — the harness must never write to them during a run.

## When an eval behaves unexpectedly

1. **Check `src/scorer.py` first.** Most unexpected results are scoring logic bugs (wrong criterion name, weights not summing to 1.0, off-by-one in score normalization).
2. Confirm the scenario YAML is valid and that criterion `name` values in the YAML match the scorer's expectations exactly.
3. Run `python -m pytest tests/ -v` to isolate which test is failing.
4. Inspect `EvalResult.breakdown` for per-criterion scores to narrow down which criterion is misbehaving.
