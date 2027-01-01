"""Pluggable domain agent registry for Personal AI.

Each personal sub-app (Health, Job Search, Finance, Habits, etc.) registers an
AgentSpec with optional context_builder(user) so the AI automatically receives
relevant user-scoped Frappe records.
"""

from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass, field
from typing import Callable

ContextBuilder = Callable[[str], str]


@dataclass
class AgentSpec:
	agent_code: str
	label: str
	category: str
	description: str
	system_prompt: str
	icon: str = "sparkles"
	context_doctype: str | None = None
	starter_prompts: list[str] = field(default_factory=list)
	context_builder: ContextBuilder | None = None


_AGENTS: dict[str, AgentSpec] = {}
_DISCOVERED = False


def register_agent(spec: AgentSpec) -> AgentSpec:
	"""Register a built-in domain agent by its unique agent_code."""
	if not spec.agent_code:
		raise ValueError("AgentSpec.agent_code must be non-empty.")
	_AGENTS[spec.agent_code] = spec
	return spec


def get_agent(agent_code: str) -> AgentSpec | None:
	discover_agents()
	return _AGENTS.get(agent_code)


def get_all_agents() -> dict[str, AgentSpec]:
	discover_agents()
	return dict(_AGENTS)


def clear_registry() -> None:
	"""Clear registered agents (useful for unit tests)."""
	global _DISCOVERED
	_AGENTS.clear()
	_DISCOVERED = False


def discover_agents() -> dict[str, AgentSpec]:
	"""Auto-import every module inside personal_ai.agents once."""
	global _DISCOVERED
	if _DISCOVERED:
		return dict(_AGENTS)

	import personal_ai.agents as agents_pkg

	for module_info in pkgutil.iter_modules(agents_pkg.__path__):
		if module_info.name.startswith("_"):
			continue
		importlib.import_module(f"{agents_pkg.__name__}.{module_info.name}")

	_DISCOVERED = True
	return dict(_AGENTS)
