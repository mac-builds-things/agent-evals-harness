"""
runner.py — Agent backend abstraction and scenario runner.

The runner is responsible for:
  1. Formatting a scenario into a prompt suitable for an agent
  2. Invoking the agent backend
  3. Collecting and normalizing the agent's response

This module defines the AgentBackend protocol and a set of concrete
implementations. All backends produce the same output shape so the scorer
doesn't need to know which backend was used.
"""

from __future__ import annotations

import abc
import time
from dataclasses import dataclass, field
from typing import Any


# ---------------------------------------------------------------------------
# Prompt formatting
# ---------------------------------------------------------------------------


def format_scenario_prompt(
    task: str,
    context_files: list[dict[str, str]],
) -> str:
    """
    Format a scenario task and its context files into a single prompt string.

    Context files are injected as fenced code blocks with their path as the
    language tag, making it natural for models to reference them.

    Example output:
        File: src/utils.py
        ```python
        def add(a, b):
            return a + b
        ```

        Task:
        Add type annotations to the `add` function and write a docstring.
    """
    parts: list[str] = []

    if context_files:
        parts.append("## Context\n")
        for file_def in context_files:
            path = file_def.get("path", "unknown")
            content = file_def.get("content", "")
            ext = path.rsplit(".", 1)[-1] if "." in path else ""
            parts.append(f"File: `{path}`\n```{ext}\n{content}\n```\n")

    parts.append(f"## Task\n\n{task.strip()}\n")

    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Agent response
# ---------------------------------------------------------------------------


@dataclass
class AgentResponse:
    """
    Normalized response from an agent backend.

    The raw `output` is the full text produced by the agent. If the agent
    produces structured output (e.g. JSON with file contents), it should be
    parsed and stored in `parsed_files`.
    """

    output: str
    parsed_files: dict[str, str] = field(default_factory=dict)  # path → content
    tokens_used: int | None = None
    latency_ms: float | None = None
    model: str | None = None
    raw_response: Any | None = None


# ---------------------------------------------------------------------------
# Backend protocol and base class
# ---------------------------------------------------------------------------


class AgentBackend(abc.ABC):
    """
    Abstract base class for agent backends.

    A backend wraps a specific model or agent (e.g. OpenAI API, local Ollama,
    a custom agent loop) and exposes a uniform `invoke` interface.

    To add a new backend:
    1. Subclass AgentBackend
    2. Implement `invoke(prompt: str, **kwargs) -> AgentResponse`
    3. Implement `name` and `config` properties
    """

    @property
    @abc.abstractmethod
    def name(self) -> str:
        """Human-readable name for this backend (used in result metadata)."""
        ...

    @property
    @abc.abstractmethod
    def config(self) -> dict[str, Any]:
        """Configuration dict (model name, temperature, etc.) for logging."""
        ...

    @abc.abstractmethod
    def invoke(self, prompt: str, **kwargs: Any) -> AgentResponse:
        """
        Invoke the agent with a formatted prompt.

        Args:
            prompt: The formatted scenario prompt (output of format_scenario_prompt).
            **kwargs: Additional backend-specific parameters.

        Returns:
            An AgentResponse with the agent's output.
        """
        ...

    @classmethod
    def from_config(cls, config: dict[str, Any]) -> "AgentBackend":
        """
        Factory: construct a backend from a config dict.

        Config shape:
            {
                "provider": "openai" | "anthropic" | "ollama" | "echo",
                "model": "gpt-4o",
                "system_prompt": "...",
                "temperature": 0.0,
                ...
            }
        """
        provider = config.get("provider", "echo")

        if provider == "openai":
            return OpenAIBackend(config=config)
        elif provider == "anthropic":
            return AnthropicBackend(config=config)
        elif provider == "ollama":
            return OllamaBackend(config=config)
        elif provider == "echo":
            return EchoBackend()
        else:
            raise ValueError(f"Unknown backend provider: {provider!r}")


# ---------------------------------------------------------------------------
# Concrete backend implementations (stubs)
# ---------------------------------------------------------------------------


class EchoBackend(AgentBackend):
    """
    A trivial backend that echoes the prompt back as its output.

    Used for testing the harness itself without invoking a real model.
    """

    @property
    def name(self) -> str:
        return "echo"

    @property
    def config(self) -> dict[str, Any]:
        return {"provider": "echo"}

    def invoke(self, prompt: str, **kwargs: Any) -> AgentResponse:
        return AgentResponse(
            output=f"[EchoBackend] Received prompt ({len(prompt)} chars)",
            model="echo",
            latency_ms=0.0,
        )


class OpenAIBackend(AgentBackend):
    """
    Backend that invokes the OpenAI Chat Completions API.

    Requires OPENAI_API_KEY environment variable.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        self._config = config
        self._model = config.get("model", "gpt-4o")
        self._system_prompt = config.get(
            "system_prompt", "You are an expert software engineer."
        )
        self._temperature = config.get("temperature", 0.0)

    @property
    def name(self) -> str:
        return f"openai/{self._model}"

    @property
    def config(self) -> dict[str, Any]:
        return {
            "provider": "openai",
            "model": self._model,
            "temperature": self._temperature,
        }

    def invoke(self, prompt: str, **kwargs: Any) -> AgentResponse:
        # TODO: implement OpenAI API call
        # import openai
        # client = openai.OpenAI()
        # start = time.monotonic()
        # response = client.chat.completions.create(
        #     model=self._model,
        #     temperature=self._temperature,
        #     messages=[
        #         {"role": "system", "content": self._system_prompt},
        #         {"role": "user", "content": prompt},
        #     ],
        # )
        # latency_ms = (time.monotonic() - start) * 1000
        # return AgentResponse(
        #     output=response.choices[0].message.content or "",
        #     tokens_used=response.usage.total_tokens if response.usage else None,
        #     latency_ms=latency_ms,
        #     model=self._model,
        #     raw_response=response,
        # )
        raise NotImplementedError("OpenAI backend not yet implemented")


class AnthropicBackend(AgentBackend):
    """
    Backend that invokes the Anthropic Messages API.

    Requires ANTHROPIC_API_KEY environment variable.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        self._config = config
        self._model = config.get("model", "claude-opus-4-5")
        self._system_prompt = config.get(
            "system_prompt", "You are an expert software engineer."
        )
        self._temperature = config.get("temperature", 0.0)

    @property
    def name(self) -> str:
        return f"anthropic/{self._model}"

    @property
    def config(self) -> dict[str, Any]:
        return {
            "provider": "anthropic",
            "model": self._model,
            "temperature": self._temperature,
        }

    def invoke(self, prompt: str, **kwargs: Any) -> AgentResponse:
        # TODO: implement Anthropic API call
        raise NotImplementedError("Anthropic backend not yet implemented")


class OllamaBackend(AgentBackend):
    """
    Backend that invokes a locally running Ollama instance.

    Requires Ollama to be running at http://localhost:11434.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        self._config = config
        self._model = config.get("model", "llama3")
        self._base_url = config.get("base_url", "http://localhost:11434")

    @property
    def name(self) -> str:
        return f"ollama/{self._model}"

    @property
    def config(self) -> dict[str, Any]:
        return {
            "provider": "ollama",
            "model": self._model,
            "base_url": self._base_url,
        }

    def invoke(self, prompt: str, **kwargs: Any) -> AgentResponse:
        # TODO: implement Ollama API call
        raise NotImplementedError("Ollama backend not yet implemented")


# ---------------------------------------------------------------------------
# Scenario runner
# ---------------------------------------------------------------------------


def run_scenario(
    scenario: Any,  # EvalScenario — typed as Any to avoid circular import
    backend: AgentBackend,
    run_id: str,
) -> tuple[AgentResponse, float]:
    """
    Run a single scenario against a backend and return the response.

    Args:
        scenario: The EvalScenario to run.
        backend: The AgentBackend to invoke.
        run_id: The run identifier (for metadata and logging).

    Returns:
        A tuple of (AgentResponse, elapsed_seconds).
    """
    context_files: list[dict[str, str]] = scenario.context.get("files", [])
    prompt = format_scenario_prompt(
        task=scenario.task,
        context_files=context_files,
    )

    start = time.monotonic()
    response = backend.invoke(prompt)
    elapsed = time.monotonic() - start

    return response, elapsed
