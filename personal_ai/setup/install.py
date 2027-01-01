import frappe

from personal_ai.ai.registry import discover_agents, get_all_agents


def after_install():
	sync_builtin_agents()


def sync_builtin_agents():
	"""Create or update AI Agent records for all registered built-in Python agents."""
	discover_agents()
	for spec in get_all_agents().values():
		if frappe.db.exists("AI Agent", spec.agent_code):
			doc = frappe.get_doc("AI Agent", spec.agent_code)
			# Preserve user edits to custom prompt/active status if already created;
			# only ensure built-in metadata is flagged.
			if not doc.is_builtin:
				doc.is_builtin = 1
				doc.save(ignore_permissions=True)
			continue

		doc = frappe.get_doc(
			{
				"doctype": "AI Agent",
				"agent_code": spec.agent_code,
				"agent_label": spec.label,
				"category": spec.category,
				"description": spec.description,
				"icon": spec.icon,
				"system_prompt": spec.system_prompt,
				"is_active": 1,
				"is_builtin": 1,
				"context_doctype": spec.context_doctype or "",
				"starter_prompts": "\n".join(spec.starter_prompts),
			}
		)
		doc.insert(ignore_permissions=True)
	frappe.db.commit()
