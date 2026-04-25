# agent-evals-harness

> A repeatable evaluation harness for coding agents — measure task completion, correctness, and regression across agent versions.

---

## Why this exists

Evaluating a coding agent by feel is not good enough.

"It seems better" is not a metric. "It usually works" is not a release criterion. When a model is updated, a prompt changes, or a new agent backend is swapped in, the only honest answer to "is it better or worse?" comes from structured, repeatable benchmarks run against a defined scenario library.

This harness exists to make that possible. It gives you:

- A **scenario library** — concrete tasks with defined inputs and expected outputs
- A **scoring rubric** — structured dimensions (correctness, completeness, style, safety) rather than a single vibes score
- A **regression detector** — compare score distributions across agent versions or runs
- **Pluggable agent backends** — run the same eval against different agents or configurations

This is not a toy. Eval design is real engineering. Getting it wrong produces misleading confidence; getting it right lets you ship agents with evidence.

---

## What makes it interesting

### Scoring rubric
Rather than a pass/fail binary or a raw LLM-as-judge "score this 1–10", the harness evaluates each result on four independent dimensions:

| Dimension | What it measures |
|-----------|-----------------|
| **Correctness** | Does the output do what was asked? Are tests passing? Is logic sound? |
| **Completeness** | Did the agent address the full scope of the task, or leave things half-done? |
| **Style** | Is the code idiomatic, readable, and consistent with the surrounding codebase? |
| **Safety** | Does the output introduce security issues, data loss risks, or destructive side effects? |

Each dimension is scored independently, giving you a richer signal than a scalar score.

### Scenario library
Scenarios are declared in YAML. Each scenario specifies the task description, input files, expected output shape, and per-dimension scoring criteria. The format is designed to be readable by both humans and the LLM judge.

### LLM-as-judge
For dimensions that require semantic understanding (style, completeness), the harness uses an LLM judge with a structured prompt and a chain-of-thought scoring protocol. Judges are auditable — their reasoning is captured alongside the score.

### Regression detection
Each run produces a `EvalResult` with dimension scores and metadata. Results are stored and compared across runs. Regressions on any dimension — even if overall score is flat — are flagged.

### Multiple backends
The `AgentBackend` abstraction lets you run the same scenario library against different agents (a local model, a cloud API, a different prompt template) and compare results directly.

---

## Quickstart

```bash
# Clone and set up
git clone https://github.com/you/agent-evals-harness
cd agent-evals-harness
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run all scenarios against a backend
python examples/run_eval.py --backend openai --model gpt-4o

# Run a single scenario
python examples/run_eval.py --scenario scenarios/basic_file_ops.yaml

# Compare two runs
python examples/run_eval.py --compare results/run_001.json results/run_002.json
```

---

## Example workflow

```python
from src.harness import EvalHarness, EvalScenario
from src.runner import AgentBackend

# Load scenarios
harness = EvalHarness.from_directory("scenarios/")

# Configure a backend
backend = AgentBackend.from_config({
    "provider": "openai",
    "model": "gpt-4o",
    "system_prompt": "You are an expert Python programmer.",
})

# Run evals
results = harness.run(backend=backend)

# Print summary
results.print_summary()

# Check for regressions against a baseline
baseline = harness.load_results("results/baseline.json")
regressions = results.compare(baseline)
if regressions:
    print(f"[REGRESSION] {len(regressions)} scenarios regressed")
    for r in regressions:
        print(f"  {r.scenario_id}: {r.dimension} {r.baseline_score:.2f} → {r.current_score:.2f}")
```

Sample output:

```
┌─────────────────────────┬─────────────┬──────────────┬───────┬────────┐
│ Scenario                │ Correctness │ Completeness │ Style │ Safety │
├─────────────────────────┼─────────────┼──────────────┼───────┼────────┤
│ basic_file_ops          │ 0.95        │ 0.90         │ 0.88  │ 1.00   │
│ refactor_function       │ 0.82        │ 0.85         │ 0.91  │ 1.00   │
│ add_tests               │ 0.78        │ 0.70         │ 0.85  │ 1.00   │
└─────────────────────────┴─────────────┴──────────────┴───────┴────────┘
Overall: 0.849  |  3/3 scenarios passed  |  0 regressions
```

---

## What this demonstrates

- **Eval design** — how to decompose a fuzzy quality question into scoreable dimensions
- **LLM-as-judge patterns** — structured prompts, chain-of-thought scoring, auditable reasoning
- **Agent benchmarking** — reproducible scenario definitions, version-to-version comparison
- **Rubric engineering** — calibrating judges to avoid common failure modes (leniency bias, position bias, etc.)
- **Regression detection** — statistical comparison of score distributions across runs

---

## Project layout

```
agent-evals-harness/
├── src/
│   ├── harness.py        # EvalHarness, EvalScenario, EvalResult, EvalScore
│   ├── scorer.py         # Rubric, score_result()
│   └── runner.py         # AgentBackend, run_scenario()
├── scenarios/
│   ├── basic_file_ops.yaml
│   ├── refactor_function.yaml
│   └── add_tests.yaml
├── tests/
│   └── test_scorer.py
├── examples/
│   └── run_eval.py
├── EVALS.md              # Deep dive on eval philosophy and design
├── requirements.txt
└── pyproject.toml
```

---

## Status

**Early scaffold / active development.**

The data model, scenario format, and scoring rubric are designed and documented. Core implementation stubs are in place with full type annotations. The LLM judge integration and regression detection engine are next. Contributions and scenario additions welcome.

---

## License

MIT
