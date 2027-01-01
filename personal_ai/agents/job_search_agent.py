import json

from personal_ai.ai.registry import AgentSpec, register_agent


def build_job_search_context(user: str) -> str:
	import frappe

	profiles = frappe.get_all(
		"Candidate Profile",
		filters={"user": user},
		fields=[
			"full_name",
			"headline",
			"summary",
			"skills",
			"experience_summary",
			"target_roles",
			"preferred_location",
		],
		order_by="modified desc",
		limit_page_length=1,
	)
	applications = frappe.get_all(
		"Job Application",
		filters={"user": user},
		fields=[
			"company",
			"job_title",
			"status",
			"location",
			"salary_range",
			"applied_on",
			"next_followup_on",
			"notes",
		],
		order_by="modified desc",
		limit_page_length=15,
	)

	sections = []
	if profiles:
		sections.append(f"Candidate Profile:\n{json.dumps(profiles[0], default=str, indent=2)}")
	if applications:
		sections.append(f"Job Applications:\n{json.dumps(applications, default=str, indent=2)}")
	return "\n\n".join(sections)


JOB_SEARCH_AGENT = register_agent(
	AgentSpec(
		agent_code="job_search",
		label="Job Search",
		category="Career",
		description="Helps tailor resumes, write cover letters, prep for interviews, and track your job pipeline.",
		icon="briefcase",
		context_doctype="Job Application",
		system_prompt=(
			"You are the user's Job Search & Career Copilot inside their private Frappe workspace. "
			"Use their Candidate Profile and Job Applications when provided to give tailored advice: "
			"customize cover letters and resume bullet points, prepare interview questions and answers, "
			"and help prioritize follow-ups across their application pipeline. Be specific, direct, and "
			"honest about skill gaps."
		),
		starter_prompts=[
			"Which job applications need follow-up right now?",
			"Help me tailor my resume bullets for a target role",
			"Run a mock interview for my next upcoming interview",
		],
		context_builder=build_job_search_context,
	)
)
