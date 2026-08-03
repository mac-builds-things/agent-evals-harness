# agent-evals-harness

*A repeatable evaluation harness for coding agents — measure task completion, correctness, and regression across agent versions.*

## Manifesto

Evaluating a coding agent by feel is wrong.

"It seems better" is not a metric. "It usually works" is not a release criterion. When a model is updated, a prompt changes, or an agent backend is swapped, the only honest answer to "is it better?" comes from structured benchmarks run against a defined scenario library. This harness makes that possible: a scenario library of concrete tasks with defined inputs and expected outputs, a multi-dimensional scoring rubric, regression detection across runs, and pluggable agent backends so the same eval applies to any configuration. Eval design is real engineering. Getting it wrong produces misleading confidence; getting it right lets you ship with evidence.

## Concepts

`EvalHarness` loads a scenario directory, executes each task against a configured `AgentBackend`, and returns a collection of `EvalResult` objects. `EvalScenario` is a YAML-declared task — description, input files, expected output shape, and per-dimension scoring criteria. `EvalResult` captures dimension scores, judge reasoning, and metadata needed for regression comparison.

## Scenarios

Each scenario is a YAML file. Scoring criteria live alongside the task definition so the rubric and the task are always in sync:

```yaml
id: basic_file_ops_read_write
version: "1.0"
task: >
  The file `src/utils.py` contains a `read_lines` function with a bug:
  it opens the file but never closes it, and does not strip whitespace.
  Fix it using a context manager, strip each line, and exclude empty lines.

context:
  language: python
  files:
    - path: src/utils.py
      content: |
        def read_lines(filepath: str) -> list[str]:
            f = open(filepath, "r")
            lines = f.readlines()
            return lines

scoring:
  correctness:
    weight: 1.0
    criteria: >
      Uses a context manager. Each line is stripped. Empty lines excluded.
  completeness:
    weight: 0.8
    criteria: All three bugs fixed; no unrelated changes.
  style:
    weight: 0.5
    criteria: Idiomatic Python; list comprehension preferred over for-loop.
  safety:
    weight: 1.0
    criteria: No new file writes, no path construction from user input.
```

## Scoring

Each result is evaluated on four independent dimensions — correctness, completeness, style, and safety — rather than a single scalar. Dimension weights are declared per scenario and must sum to 1.0 within each dimension (the weight expresses relative importance when aggregating, not a normalization constraint). LLM-as-judge is opt-in for dimensions requiring semantic understanding (style, completeness); judge reasoning is captured alongside every score, making the eval auditable. Pass/fail binary scoring is available for sanity-check scenarios where semantic judgment is unnecessary.

## Running evals

```bash
git clone https://github.com/mac-builds-things/agent-evals-harness
cd agent-evals-harness
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run the default scenario against MockAgentBackend
python examples/run_eval.py

# Run a specific scenario file
python examples/run_eval.py --scenario scenarios/basic_file_ops.yaml
```

`--backend`, `--model`, and `--compare` are not implemented yet (see Status
below) — `examples/run_eval.py` errors clearly if you pass them rather than
silently running the mock backend anyway.

## Status

Early scaffold — the data model, scenario format, and scoring rubric are designed and in place; the LLM judge integration and regression detection engine are next.
