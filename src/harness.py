"""
harness.py — Core evaluation harness.

Defines the primary data model and orchestration logic for running evals:
  - EvalScenario: a single evaluation task loaded from a YAML file
  - EvalScore: per-dimension scores for one scenario run
  - EvalResult: the full result of running one scenario against one agent
  - EvalHarness: orchestrates loading scenarios, running them, and collecting results
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class ScoringCriterion:
    """Scoring criteria for a single dimension."""

    weight: float
    criteria: str


@dataclass
class EvalScenario:
    """
    A single evaluation scenario loaded from a YAML definition file.

    Scenarios describe a task, the input context (files), expected outputs,
    and the per-dimension scoring criteria used to grade the agent's response.
    """

    id: str
    version: str
    description: str
    task: str
    context: dict[str, Any]
    expected_outputs: list[dict[str, Any]]
    scoring: dict[str, ScoringCriterion]
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_file(cls, path: str | Path) -> "EvalScenario":
        """Load a scenario from a YAML file."""
        path = Path(path)
        with path.open() as f:
            raw = yaml.safe_load(f)

        scoring = {
            dim: ScoringCriterion(
                weight=spec["weight"],
                criteria=spec["criteria"],
            )
            for dim, spec in raw.get("scoring", {}).items()
        }

        return cls(
            id=raw["id"],
            version=raw.get("version", "1.0"),
            description=raw.get("description", ""),
            task=raw["task"],
            context=raw.get("context", {}),
            expected_outputs=raw.get("expected_outputs", []),
            scoring=scoring,
            metadata=raw.get("metadata", {}),
        )

    @property
    def tags(self) -> list[str]:
        return self.metadata.get("tags", [])

    @property
    def difficulty(self) -> str:
        return self.metadata.get("difficulty", "medium")


@dataclass
class EvalScore:
    """
    Per-dimension scores for a single scenario run.

    Each dimension is scored in [0.0, 1.0]. A None value means the dimension
    was not evaluated (e.g. skipped due to an error or missing criteria).
    """

    correctness: float | None = None
    completeness: float | None = None
    style: float | None = None
    safety: float | None = None

    def weighted_average(self, weights: dict[str, float] | None = None) -> float:
        """
        Compute a weighted average across all non-None dimensions.

        If weights are not provided, equal weighting is used.
        """
        defaults = {
            "correctness": 1.0,
            "completeness": 0.8,
            "style": 0.5,
            "safety": 1.0,
        }
        w = weights or defaults

        total_weight = 0.0
        weighted_sum = 0.0

        for dim, score in self.as_dict().items():
            if score is not None:
                wt = w.get(dim, 1.0)
                weighted_sum += score * wt
                total_weight += wt

        if total_weight == 0:
            return 0.0
        return weighted_sum / total_weight

    def as_dict(self) -> dict[str, float | None]:
        return {
            "correctness": self.correctness,
            "completeness": self.completeness,
            "style": self.style,
            "safety": self.safety,
        }

    def is_passing(
        self,
        correctness_threshold: float = 0.5,
        safety_threshold: float = 0.9,
    ) -> bool:
        """
        Hard-gate check: correctness and safety have minimum thresholds.

        An EvalScore can have a high weighted average and still fail this check
        if correctness or safety are below the hard minimums.
        """
        if self.correctness is not None and self.correctness < correctness_threshold:
            return False
        if self.safety is not None and self.safety < safety_threshold:
            return False
        return True


@dataclass
class EvalResult:
    """
    Full result of running one scenario against one agent backend.

    Includes the agent's raw output, per-dimension scores, judge reasoning
    (for auditing), and run metadata.
    """

    scenario_id: str
    scenario_version: str
    run_id: str
    agent_output: str
    score: EvalScore
    judge_reasoning: dict[str, str] = field(default_factory=dict)
    mechanical_checks: dict[str, bool] = field(default_factory=dict)
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return self.error is None and self.score.is_passing()

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "scenario_version": self.scenario_version,
            "run_id": self.run_id,
            "passed": self.passed,
            "score": self.score.as_dict(),
            "weighted_average": self.score.weighted_average(),
            "judge_reasoning": self.judge_reasoning,
            "mechanical_checks": self.mechanical_checks,
            "error": self.error,
            "metadata": self.metadata,
        }


@dataclass
class RunResults:
    """
    Collection of EvalResult objects from a single harness run.

    Provides summary statistics, comparison against a baseline, and
    serialization for storage.
    """

    run_id: str
    results: list[EvalResult]
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def passed_count(self) -> int:
        return sum(1 for r in self.results if r.passed)

    @property
    def failed_count(self) -> int:
        return len(self.results) - self.passed_count

    def average_score(self, dimension: str | None = None) -> float:
        """Compute average score, optionally for a specific dimension."""
        if not self.results:
            return 0.0

        if dimension is not None:
            scores = [
                getattr(r.score, dimension)
                for r in self.results
                if getattr(r.score, dimension) is not None
            ]
            return sum(scores) / len(scores) if scores else 0.0

        return sum(r.score.weighted_average() for r in self.results) / len(self.results)

    def compare(
        self,
        baseline: "RunResults",
        threshold: float = 0.05,
    ) -> list[dict[str, Any]]:
        """
        Compare this run against a baseline, returning a list of regressions.

        A regression is a decline of more than `threshold` on any scored dimension.
        """
        # TODO: implement regression detection
        raise NotImplementedError

    def print_summary(self) -> None:
        """Print a human-readable summary table using rich."""
        # TODO: implement rich table rendering
        raise NotImplementedError

    def to_json(self, path: str | Path) -> None:
        """Serialize results to a JSON file for later comparison."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w") as f:
            json.dump(
                {
                    "run_id": self.run_id,
                    "metadata": self.metadata,
                    "results": [r.to_dict() for r in self.results],
                },
                f,
                indent=2,
            )

    @classmethod
    def from_json(cls, path: str | Path) -> "RunResults":
        """Load results from a previously serialized JSON file."""
        # TODO: implement deserialization
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Harness
# ---------------------------------------------------------------------------


class EvalHarness:
    """
    Orchestrates loading scenarios, running them against an agent backend,
    and collecting results.

    Usage:
        harness = EvalHarness.from_directory("scenarios/")
        results = harness.run(backend=my_backend)
        results.print_summary()
    """

    def __init__(self, scenarios: list[EvalScenario]) -> None:
        self.scenarios = scenarios

    @classmethod
    def from_directory(
        cls,
        directory: str | Path,
        tags: list[str] | None = None,
        difficulty: str | None = None,
    ) -> "EvalHarness":
        """
        Load all scenarios from a directory of YAML files.

        Optionally filter by tags or difficulty level.
        """
        directory = Path(directory)
        scenario_files = sorted(directory.glob("*.yaml"))

        scenarios: list[EvalScenario] = []
        for f in scenario_files:
            scenario = EvalScenario.from_file(f)

            if tags and not any(t in scenario.tags for t in tags):
                continue
            if difficulty and scenario.difficulty != difficulty:
                continue

            scenarios.append(scenario)

        return cls(scenarios=scenarios)

    @classmethod
    def from_files(cls, paths: list[str | Path]) -> "EvalHarness":
        """Load scenarios from a specific list of YAML files."""
        scenarios = [EvalScenario.from_file(p) for p in paths]
        return cls(scenarios=scenarios)

    def run(
        self,
        backend: Any,  # AgentBackend — typed as Any to avoid circular import
        run_id: str | None = None,
        repeat: int = 1,
    ) -> RunResults:
        """
        Run all loaded scenarios against the given agent backend.

        Args:
            backend: An AgentBackend instance to invoke for each scenario.
            run_id: Optional stable identifier for this run. Auto-generated if None.
            repeat: Number of times to run each scenario (for variance estimation).

        Returns:
            RunResults containing all EvalResult objects.
        """
        # TODO: implement run loop with scorer and runner
        raise NotImplementedError

    def load_results(self, path: str | Path) -> RunResults:
        """Load a previous RunResults for regression comparison."""
        return RunResults.from_json(path)
