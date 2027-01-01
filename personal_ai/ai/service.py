"""Chat orchestration service bridging Frappe DocTypes, Agents, and AI Providers."""

from __future__ import annotations

import json

import frappe
from frappe import _
from frappe.utils import now_datetime

from personal_ai.ai.providers import AIResponse, ProviderConfig, get_provider
from personal_ai.ai.registry import discover_agents, get_agent


def get_default_provider_profile():
	settings = frappe.get_single("Personal AI Settings")
	if settings.default_provider:
		return frappe.get_doc("AI Provider Profile", settings.default_provider)

	default_name = frappe.db.get_value("AI Provider Profile", {"is_default": 1}, "name")
	if default_name:
		return frappe.get_doc("AI Provider Profile", default_name)

	first_name = frappe.db.get_value("AI Provider Profile", {}, "name", order_by="creation asc")
	if first_name:
		return frappe.get_doc("AI Provider Profile", first_name)

	frappe.throw(
		_("Please configure an AI Provider Profile and set a default in Personal AI Settings.")
	)


def build_provider_from_profile(profile_doc):
	api_key = None
	if profile_doc.api_key:
		api_key = profile_doc.get_password("api_key")

	config = ProviderConfig(
		provider_type=profile_doc.provider_type,
		model_name=profile_doc.model_name,
		api_key=api_key,
		base_url=profile_doc.base_url,
		temperature=profile_doc.temperature if profile_doc.temperature is not None else 0.7,
		max_tokens=profile_doc.max_tokens or 2048,
	)
	return get_provider(config)


def _build_generic_doctype_context(doctype: str, user: str, limit: int = 10) -> str:
	if not doctype or not frappe.db.exists("DocType", doctype):
		return ""

	meta = frappe.get_meta(doctype)
	filters = {}
	if meta.has_field("user"):
		filters["user"] = user
	elif meta.has_field("owner"):
		filters["owner"] = user

	preferred_fields = [
		df.fieldname
		for df in meta.fields
		if df.fieldtype in ("Data", "Select", "Date", "Datetime", "Int", "Float", "Currency", "Small Text")
		and not df.hidden
	][:8]
	fields = ["name", "modified", *preferred_fields]

	rows = frappe.get_all(
		doctype,
		filters=filters,
		fields=list(dict.fromkeys(fields)),
		order_by="modified desc",
		limit_page_length=limit,
	)
	if not rows:
		return ""
	return f"Recent {doctype} records for user:\n{json.dumps(rows, default=str, indent=2)}"


def build_system_prompt(agent_doc, user: str, enable_context: bool = True) -> str:
	discover_agents()
	parts = []
	if agent_doc.system_prompt:
		parts.append(agent_doc.system_prompt.strip())

	if enable_context:
		context_text = ""
		spec = get_agent(agent_doc.agent_code)
		if spec and spec.context_builder:
			try:
				context_text = spec.context_builder(user) or ""
			except Exception:
				frappe.log_error(
					frappe.get_traceback(),
					f"Personal AI context builder failed for {agent_doc.agent_code}",
				)
		elif agent_doc.context_doctype:
			context_text = _build_generic_doctype_context(agent_doc.context_doctype, user)

		if context_text:
			parts.append(f"---\nUser Context (private data from Frappe):\n{context_text}\n---")

	return "\n\n".join(parts).strip()


def send_chat_message(conversation_name: str, user_message: str, user: str | None = None) -> dict:
	user = user or frappe.session.user
	if not user_message or not user_message.strip():
		frappe.throw(_("Message cannot be empty."))

	conversation = frappe.get_doc("AI Conversation", conversation_name)
	if conversation.user != user and "System Manager" not in frappe.get_roles(user):
		frappe.throw(_("Not permitted to access this conversation."), frappe.PermissionError)

	settings = frappe.get_single("Personal AI Settings")
	max_history = int(settings.max_history_messages or 20)
	enable_context = bool(settings.enable_context_injection)

	agent_code = conversation.agent or "general"
	agent_doc = frappe.get_doc("AI Agent", agent_code)

	# Persist user message first
	user_msg_doc = frappe.get_doc(
		{
			"doctype": "AI Message",
			"conversation": conversation.name,
			"role": "user",
			"content": user_message.strip(),
		}
	)
	user_msg_doc.insert(ignore_permissions=True)

	# Load recent history
	history_rows = frappe.get_all(
		"AI Message",
		filters={"conversation": conversation.name},
		fields=["role", "content"],
		order_by="creation desc",
		limit_page_length=max_history,
	)
	history_rows.reverse()

	system_prompt = build_system_prompt(agent_doc, user=user, enable_context=enable_context)
	profile_doc = get_default_provider_profile()
	provider = build_provider_from_profile(profile_doc)
	ai_reply: AIResponse = provider.chat(messages=history_rows, system_prompt=system_prompt)

	assistant_msg_doc = frappe.get_doc(
		{
			"doctype": "AI Message",
			"conversation": conversation.name,
			"role": "assistant",
			"content": ai_reply.content,
			"provider_used": ai_reply.provider,
			"model_used": ai_reply.model,
			"tokens_used": ai_reply.tokens_used,
		}
	)
	assistant_msg_doc.insert(ignore_permissions=True)

	conversation.last_message_at = now_datetime()
	conversation.save(ignore_permissions=True)

	return {
		"conversation": conversation.name,
		"user_message": {
			"name": user_msg_doc.name,
			"role": "user",
			"content": user_msg_doc.content,
		},
		"assistant_message": {
			"name": assistant_msg_doc.name,
			"role": "assistant",
			"content": assistant_msg_doc.content,
			"provider_used": ai_reply.provider,
			"model_used": ai_reply.model,
			"tokens_used": ai_reply.tokens_used,
		},
	}
