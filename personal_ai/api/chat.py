"""Whitelisted Frappe API endpoints for the Personal AI Hub and integrations."""

from __future__ import annotations

import frappe
from frappe import _

from personal_ai.ai.service import build_provider_from_profile, send_chat_message


@frappe.whitelist()
def list_agents() -> list[dict]:
	agents = frappe.get_all(
		"AI Agent",
		filters={"is_active": 1},
		fields=[
			"name",
			"agent_code",
			"agent_label",
			"category",
			"description",
			"icon",
			"context_doctype",
			"starter_prompts",
			"is_builtin",
		],
		order_by="is_builtin desc, agent_label asc",
	)
	for agent in agents:
		raw_prompts = agent.get("starter_prompts") or ""
		agent["starter_prompts"] = [line.strip() for line in raw_prompts.splitlines() if line.strip()]
	return agents


@frappe.whitelist()
def list_conversations(agent_code: str | None = None) -> list[dict]:
	filters = {"user": frappe.session.user, "status": "Active"}
	if agent_code:
		filters["agent"] = agent_code
	return frappe.get_all(
		"AI Conversation",
		filters=filters,
		fields=["name", "title", "agent", "last_message_at", "modified"],
		order_by="coalesce(last_message_at, modified) desc",
		limit_page_length=50,
	)


@frappe.whitelist()
def create_conversation(title: str | None = None, agent_code: str = "general") -> dict:
	if not frappe.db.exists("AI Agent", agent_code):
		frappe.throw(_("Unknown AI Agent: {0}").format(agent_code))

	doc = frappe.get_doc(
		{
			"doctype": "AI Conversation",
			"title": (title or "New Chat").strip()[:140],
			"user": frappe.session.user,
			"agent": agent_code,
			"status": "Active",
		}
	)
	doc.insert(ignore_permissions=True)
	return {
		"name": doc.name,
		"title": doc.title,
		"agent": doc.agent,
		"last_message_at": doc.last_message_at,
	}


@frappe.whitelist()
def get_messages(conversation: str) -> list[dict]:
	conv = frappe.get_doc("AI Conversation", conversation)
	if conv.user != frappe.session.user and "System Manager" not in frappe.get_roles():
		frappe.throw(_("Not permitted to access this conversation."), frappe.PermissionError)

	return frappe.get_all(
		"AI Message",
		filters={"conversation": conversation},
		fields=["name", "role", "content", "provider_used", "model_used", "tokens_used", "creation"],
		order_by="creation asc",
		limit_page_length=200,
	)


@frappe.whitelist()
def send_message(message: str, conversation: str | None = None, agent_code: str = "general") -> dict:
	if not conversation:
		title = (message or "New Chat").strip()[:60]
		conv = create_conversation(title=title, agent_code=agent_code)
		conversation = conv["name"]
	else:
		conv_title = frappe.db.get_value("AI Conversation", conversation, "title")
		if conv_title == "New Chat":
			frappe.db.set_value("AI Conversation", conversation, "title", message.strip()[:60])

	return send_chat_message(conversation_name=conversation, user_message=message)


@frappe.whitelist()
def test_provider(provider_name: str) -> dict:
	frappe.only_for("System Manager")
	profile = frappe.get_doc("AI Provider Profile", provider_name)
	provider = build_provider_from_profile(profile)
	reply = provider.chat(
		messages=[{"role": "user", "content": "Reply with exactly: OK"}],
		system_prompt="You are a connectivity check. Reply concisely.",
	)
	return {
		"ok": True,
		"provider": reply.provider,
		"model": reply.model,
		"response": reply.content,
		"tokens_used": reply.tokens_used,
	}
