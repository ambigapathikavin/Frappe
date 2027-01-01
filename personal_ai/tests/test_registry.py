import unittest

from personal_ai.ai.registry import AgentSpec, clear_registry, discover_agents, get_agent, register_agent


class TestAgentRegistry(unittest.TestCase):
	def test_discovers_builtin_agents(self):
		clear_registry()
		agents = discover_agents()
		self.assertIn("general", agents)
		self.assertIn("health", agents)
		self.assertIn("job_search", agents)
		self.assertIsNotNone(get_agent("health").context_builder)
		self.assertIsNotNone(get_agent("job_search").context_builder)

	def test_register_custom_future_agent(self):
		clear_registry()
		discover_agents()
		spec = AgentSpec(
			agent_code="finance",
			label="Personal Finance",
			category="Finance",
			description="Tracks budgets and expenses.",
			system_prompt="You are a personal finance assistant.",
		)
		register_agent(spec)
		self.assertIs(get_agent("finance"), spec)


if __name__ == "__main__":
	unittest.main()
