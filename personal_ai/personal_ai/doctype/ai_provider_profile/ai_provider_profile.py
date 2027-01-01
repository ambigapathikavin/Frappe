import frappe
from frappe.model.document import Document


class AIProviderProfile(Document):
	def validate(self):
		if self.is_default:
			frappe.db.set_value(
				"AI Provider Profile",
				{"name": ["!=", self.name], "is_default": 1},
				"is_default",
				0,
			)
