"""
run_eval.py — End-to-end example of the agent-evals-harness API.

This script shows how to:
  1. Load a scenario from a YAML file
  2. Create an EvalHarness
  3. Run the harness against a mock agent backend
  4. Inspect and print the resulting score

Run from the repo root:
    python examples/run_eval.py

No real LLM is required — a MockAgentBackend is used so the script always
completes without API keys or network access.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow running from the repo root without installing the package
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.harness import EvalHarness, EvalResult, EvalScore, EvalScenario
from src.scorer import Rubric, score_result


# ---------------------------------------------------------------------------
# Mock agent backend
# ---------------------------------------------------------------------------


class MockAgentBackend:
    """
    A deterministic mock backend that returns a hard-coded response.

    In a real integration this class would call an LLM API (OpenAI, Anthropic,
    etc.) and return the model's text output. Here we return a canned response
    so the example is self-contained.
    """

    def __init__(self, response: str) -> None:
        self.response = response

    def run(self, task: str, context_files: list[dict]) -> str:  # noqa: ARG002
        """Return the mock response regardless of the task."""
        return self.response


# ---------------------------------------------------------------------------
# Mock LLM judge
# ---------------------------------------------------------------------------


class MockJudge:
    """
    Returns a fixed score for every dimension.

    Replace this with a real LLMJudge implementation backed by an API call
    to get meaningful scores.
    """

    def __init__(self, score: float = 0.85) -> None:
        self._score = score

    def score(self, dimension: str, **kwargs) -> tuple[float, str]:  # noqa: ANN003
        reasoning = (
            f"[mock] Dimension '{dimension}' scored {self._score:.2f} "
            "(this is a placeholder from MockJudge)"
        )
        return self._score, reasoning


# ---------------------------------------------------------------------------
# Manual run helper — mirrors what EvalHarness.run() will do when implemented
# ---------------------------------------------------------------------------


def run_scenario(
    scenario: EvalScenario,
    backend: MockAgentBackend,
    judge: MockJudge,
    rubric: Rubric,
) -> EvalResult:
    """Run a single scenario and return a scored EvalResult."""
    import uuid

    run_id = str(uuid.uuid4())[:8]
    context_files: list[dict] = scenario.context.get("files", [])

    # Step 1 — invoke the agent
    agent_output = backend.run(task=scenario.task, context_files=context_files)

    # Step 2 — score the output
    scoring_criteria = {
        dim: {"weight": crit.weight, "criteria": crit.criteria}
        for dim, crit in scenario.scoring.items()
    }

    eval_score, judge_reasoning, mechanical = score_result(
        scenario_id=scenario.id,
        task=scenario.task,
        context_files=context_files,
        agent_output=agent_output,
        expected_outputs=scenario.expected_outputs,
        scoring_criteria=scoring_criteria,
        rubric=rubric,
        judge=judge,
    )

    return EvalResult(
        scenario_id=scenario.id,
        scenario_version=scenario.version,
        run_id=run_id,
        agent_output=agent_output,
        score=eval_score,
        judge_reasoning=judge_reasoning,
        mechanical_checks=mechanical,
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run agent-evals-harness scenarios against a MockAgentBackend.",
    )
    parser.add_argument(
        "--scenario",
        type=Path,
        default=None,
        help="Path to a scenario YAML file (default: scenarios/basic_file_ops.yaml).",
    )
    parser.add_argument(
        "--backend",
        choices=["openai", "anthropic"],
        default=None,
        help=(
            "Not yet implemented — this example always runs against "
            "MockAgentBackend. See the README Status section."
        ),
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Not yet implemented — requires --backend, which isn't implemented yet.",
    )
    parser.add_argument(
        "--compare",
        nargs=2,
        metavar=("RUN_A", "RUN_B"),
        default=None,
        help="Not yet implemented — regression comparison is on the roadmap.",
    )
    args = parser.parse_args()

    if args.backend or args.model or args.compare:
        parser.error(
            "--backend/--model/--compare are not implemented yet (early scaffold — "
            "see README Status). This example only supports --scenario against "
            "MockAgentBackend; passing these flags used to be silently ignored, "
            "which made the example look like it ran a real backend when it didn't."
        )

    return args


def main() -> None:
    args = parse_args()
    scenarios_dir = Path(__file__).parent.parent / "scenarios"

    # --- Load a single scenario ---
    scenario_path = args.scenario or (scenarios_dir / "basic_file_ops.yaml")
    if not scenario_path.exists():
        print(f"Scenario file not found: {scenario_path}")
        print("Make sure you run this from the repo root.")
        sys.exit(1)

    print(f"Loading scenario: {scenario_path.name}")
    scenario = EvalScenario.from_file(scenario_path)
    print(f"  id:          {scenario.id}")
    print(f"  difficulty:  {scenario.difficulty}")
    print(f"  tags:        {', '.join(scenario.tags)}")
    print()

    # --- Create a harness from the full scenarios directory ---
    print("Creating harness from scenarios directory...")
    harness = EvalHarness.from_files([scenario_path])
    print(f"  Loaded {len(harness.scenarios)} scenario(s)")
    print()

    # --- Set up a mock backend and judge ---
    mock_response = (
        "```python\n"
        "def read_lines(filepath: str) -> list[str]:\n"
        '    """Read a text file and return its non-empty lines, stripped of whitespace."""\n'
        "    with open(filepath) as f:\n"
        "        return [line.strip() for line in f if line.strip()]\n"
        "```"
    )
    backend = MockAgentBackend(response=mock_response)
    judge = MockJudge(score=0.9)
    rubric = Rubric.default()

    # --- Run the scenario ---
    print("Running scenario against MockAgentBackend...")
    result = run_scenario(scenario, backend, judge, rubric)
    print(f"  run_id: {result.run_id}")
    print(f"  passed: {result.passed}")
    print()

    # --- Print the score ---
    print("Score breakdown:")
    for dim, val in result.score.as_dict().items():
        if val is not None:
            bar = "#" * int(val * 20)
            print(f"  {dim:<14} {val:.2f}  [{bar:<20}]")
        else:
            print(f"  {dim:<14} (not scored)")

    weighted = result.score.weighted_average()
    print()
    print(f"  Weighted average: {weighted:.3f}")
    print()

    # --- Print judge reasoning (for auditability) ---
    if result.judge_reasoning:
        print("Judge reasoning:")
        for dim, reasoning in result.judge_reasoning.items():
            print(f"  [{dim}] {reasoning}")
        print()

    print("Done. Replace MockAgentBackend and MockJudge with real implementations")
    print("to run against a live LLM.")


if __name__ == "__main__":
    main()
