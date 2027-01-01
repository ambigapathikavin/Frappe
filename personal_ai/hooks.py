app_name = "personal_ai"
app_title = "Personal AI"
app_publisher = "Kavin"
app_description = "Modular Personal AI platform with pluggable domain agents (Personal Health, Job Search, and more)."
app_email = "kavin@example.com"
app_license = "mit"

# Install hooks
after_install = "personal_ai.setup.install.after_install"
after_migrate = "personal_ai.setup.install.sync_builtin_agents"

# Fixtures or Desk customization can be added here as new modules are built.
