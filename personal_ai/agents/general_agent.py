from personal_ai.ai.registry import AgentSpec, register_agent

GENERAL_AGENT = register_agent(
	AgentSpec(
		agent_code="general",
		label="General Assistant",
		category="Core",
		description="Your everyday personal AI assistant for planning, writing, brainstorming, and questions.",
		icon="sparkles",
		system_prompt=(
			"You are a helpful, concise, and practical Personal AI assistant running inside the user's "
			"private Frappe workspace. Help them think clearly, organize tasks, draft text, and solve "
			"problems step by step. Ask brief clarifying questions when important context is missing."
		),
		starter_prompts=[
			"Help me plan my priorities for this week",
			"Summarize the key trade-offs of a decision I'm making",
			"Turn my rough notes into a clear action list",
		],
	)
)
