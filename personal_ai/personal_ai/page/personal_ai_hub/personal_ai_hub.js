frappe.pages["personal-ai-hub"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Personal AI Hub"),
		single_column: true,
	});

	new PersonalAIHub(page);
};

class PersonalAIHub {
	constructor(page) {
		this.page = page;
		this.agents = [];
		this.conversations = [];
		this.current_agent = null;
		this.current_conversation = null;
		this.sending = false;

		this.setup_actions();
		this.render_shell();
		this.load_agents();
	}

	setup_actions() {
		this.page.set_primary_action(__("New Chat"), () => this.start_new_chat(), "add");
		this.page.add_inner_button(__("AI Settings"), () =>
			frappe.set_route("Form", "Personal AI Settings")
		);
		this.page.add_inner_button(__("Manage Agents"), () =>
			frappe.set_route("List", "AI Agent")
		);
	}

	render_shell() {
		this.$root = $(`
			<div class="pai-hub">
				<aside class="pai-sidebar">
					<div class="pai-section-title">${__("Agents")}</div>
					<div class="pai-agent-list"></div>
					<div class="pai-section-title pai-mt">${__("Recent Chats")}</div>
					<div class="pai-conversation-list"></div>
				</aside>
				<section class="pai-main">
					<header class="pai-chat-header">
						<div>
							<h4 class="pai-agent-title">${__("Select an agent")}</h4>
							<p class="pai-agent-desc text-muted mb-0"></p>
						</div>
					</header>
					<div class="pai-messages"></div>
					<div class="pai-composer">
						<textarea
							class="form-control pai-input"
							rows="2"
							placeholder="${__("Ask your personal AI... (Ctrl+Enter to send)")}"
						></textarea>
						<button class="btn btn-primary pai-send-btn">${__("Send")}</button>
					</div>
				</section>
			</div>
		`);
		$(this.page.body).empty().append(this.$root);

		this.$agent_list = this.$root.find(".pai-agent-list");
		this.$conv_list = this.$root.find(".pai-conversation-list");
		this.$messages = this.$root.find(".pai-messages");
		this.$input = this.$root.find(".pai-input");
		this.$send_btn = this.$root.find(".pai-send-btn");

		this.$send_btn.on("click", () => this.send_message());
		this.$input.on("keydown", (e) => {
			if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
				e.preventDefault();
				this.send_message();
			}
		});
	}

	async load_agents() {
		const res = await frappe.call("personal_ai.api.chat.list_agents");
		this.agents = res.message || [];
		this.render_agents();
		if (this.agents.length) {
			this.select_agent(this.agents[0].agent_code);
		}
	}

	render_agents() {
		this.$agent_list.empty();
		for (const agent of this.agents) {
			const active = this.current_agent && this.current_agent.agent_code === agent.agent_code;
			const $item = $(`
				<button class="pai-list-item ${active ? "is-active" : ""}">
					<span class="pai-item-label"></span>
					<span class="pai-item-meta"></span>
				</button>
			`);
			$item.find(".pai-item-label").text(agent.agent_label);
			$item.find(".pai-item-meta").text(agent.category || "Custom");
			$item.on("click", () => this.select_agent(agent.agent_code));
			this.$agent_list.append($item);
		}
	}

	async select_agent(agent_code) {
		this.current_agent = this.agents.find((a) => a.agent_code === agent_code) || null;
		this.current_conversation = null;
		this.render_agents();

		if (this.current_agent) {
			this.$root.find(".pai-agent-title").text(this.current_agent.agent_label);
			this.$root.find(".pai-agent-desc").text(this.current_agent.description || "");
		}
		await this.load_conversations();
		this.render_empty_state();
	}

	async load_conversations() {
		if (!this.current_agent) return;
		const res = await frappe.call({
			method: "personal_ai.api.chat.list_conversations",
			args: { agent_code: this.current_agent.agent_code },
		});
		this.conversations = res.message || [];
		this.render_conversations();
	}

	render_conversations() {
		this.$conv_list.empty();
		if (!this.conversations.length) {
			this.$conv_list.append(`<div class="text-muted small px-2">${__("No chats yet")}</div>`);
			return;
		}
		for (const conv of this.conversations) {
			const active = this.current_conversation === conv.name;
			const $item = $(`<button class="pai-list-item ${active ? "is-active" : ""}"></button>`);
			$item.text(conv.title || __("Untitled Chat"));
			$item.on("click", () => this.open_conversation(conv.name));
			this.$conv_list.append($item);
		}
	}

	start_new_chat() {
		this.current_conversation = null;
		this.render_conversations();
		this.render_empty_state();
		this.$input.focus();
	}

	render_empty_state() {
		this.$messages.empty();
		const prompts = (this.current_agent && this.current_agent.starter_prompts) || [];
		const $empty = $(`
			<div class="pai-empty">
				<p class="text-muted">${__("Start a conversation with")} <strong></strong></p>
				<div class="pai-starters"></div>
			</div>
		`);
		$empty.find("strong").text(this.current_agent ? this.current_agent.agent_label : "Personal AI");
		const $starters = $empty.find(".pai-starters");
		for (const prompt of prompts) {
			const $btn = $(`<button class="btn btn-default btn-sm pai-starter-btn"></button>`);
			$btn.text(prompt);
			$btn.on("click", () => {
				this.$input.val(prompt);
				this.send_message();
			});
			$starters.append($btn);
		}
		this.$messages.append($empty);
	}

	async open_conversation(conversation_name) {
		this.current_conversation = conversation_name;
		this.render_conversations();
		const res = await frappe.call({
			method: "personal_ai.api.chat.get_messages",
			args: { conversation: conversation_name },
		});
		this.$messages.empty();
		for (const msg of res.message || []) {
			this.append_message(msg.role, msg.content, msg);
		}
		this.scroll_to_bottom();
	}

	append_message(role, content, meta) {
		this.$messages.find(".pai-empty").remove();
		const is_user = role === "user";
		const rendered = is_user
			? frappe.utils.escape_html(content).replace(/\n/g, "<br>")
			: frappe.markdown(content || "");
		const meta_text =
			!is_user && meta && meta.model_used ? `${meta.provider_used || ""} · ${meta.model_used}` : "";

		const $msg = $(`
			<div class="pai-msg ${is_user ? "is-user" : "is-assistant"}">
				<div class="pai-msg-bubble"></div>
				${meta_text ? `<div class="pai-msg-meta"></div>` : ""}
			</div>
		`);
		$msg.find(".pai-msg-bubble").html(rendered);
		if (meta_text) {
			$msg.find(".pai-msg-meta").text(meta_text);
		}
		this.$messages.append($msg);
	}

	async send_message() {
		if (this.sending || !this.current_agent) return;
		const text = (this.$input.val() || "").trim();
		if (!text) return;

		this.sending = true;
		this.$send_btn.prop("disabled", true);
		this.$input.val("");
		this.append_message("user", text);
		const $typing = $(`<div class="pai-msg is-assistant pai-typing"><div class="pai-msg-bubble">${__("Thinking...")}</div></div>`);
		this.$messages.append($typing);
		this.scroll_to_bottom();

		try {
			const res = await frappe.call({
				method: "personal_ai.api.chat.send_message",
				args: {
					message: text,
					conversation: this.current_conversation,
					agent_code: this.current_agent.agent_code,
				},
			});
			$typing.remove();
			const payload = res.message || {};
			this.current_conversation = payload.conversation;
			const reply = payload.assistant_message || {};
			this.append_message("assistant", reply.content || "", reply);
			this.scroll_to_bottom();
			await this.load_conversations();
		} catch (err) {
			$typing.remove();
			frappe.msgprint({
				title: __("Personal AI Error"),
				indicator: "red",
				message: err.message || __("Could not get a response from the AI provider."),
			});
		} finally {
			this.sending = false;
			this.$send_btn.prop("disabled", false);
			this.$input.focus();
		}
	}

	scroll_to_bottom() {
		this.$messages.scrollTop(this.$messages[0].scrollHeight);
	}
}
