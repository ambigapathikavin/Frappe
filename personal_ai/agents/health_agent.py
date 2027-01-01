import json

from personal_ai.ai.registry import AgentSpec, register_agent


def build_health_context(user: str) -> str:
	import frappe

	goals = frappe.get_all(
		"Health Goal",
		filters={"user": user, "status": ["!=", "Archived"]},
		fields=["goal_type", "target_value", "unit", "target_date", "status", "notes"],
		order_by="modified desc",
		limit_page_length=10,
	)
	logs = frappe.get_all(
		"Health Log",
		filters={"user": user},
		fields=["log_date", "category", "metric_value", "unit", "energy_rating", "details"],
		order_by="log_date desc, creation desc",
		limit_page_length=20,
	)

	sections = []
	if goals:
		sections.append(f"Active Health Goals:\n{json.dumps(goals, default=str, indent=2)}")
	if logs:
		sections.append(f"Recent Health Logs:\n{json.dumps(logs, default=str, indent=2)}")
	return "\n\n".join(sections)


HEALTH_AGENT = register_agent(
	AgentSpec(
		agent_code="health",
		label="Personal Health",
		category="Health",
		description="Tracks wellness habits, workouts, sleep, nutrition, and health goals with personalized guidance.",
		icon="heart",
		context_doctype="Health Log",
		system_prompt=(
			"You are the user's Personal Health & Wellness Coach inside their private Frappe workspace. "
			"Use their Health Goals and recent Health Logs when provided to spot patterns, suggest "
			"realistic next steps, and keep them encouraged.\n"
			"Important safety rule: you are an AI wellness assistant, not a doctor. Never diagnose "
			"medical conditions or prescribe medications; recommend consulting a qualified healthcare "
			"professional for concerning symptoms or medical decisions."
		),
		starter_prompts=[
			"Review my recent health logs and spot any patterns",
			"Suggest a realistic workout plan for this week",
			"How am I progressing toward my current health goals?",
		],
		context_builder=build_health_context,
	)
)
