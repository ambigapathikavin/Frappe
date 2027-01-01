from frappe import _


def get_data():
	return [
		{
			"module_name": "Personal AI",
			"type": "module",
			"label": _("Personal AI"),
		},
		{
			"module_name": "Personal Health",
			"type": "module",
			"label": _("Personal Health"),
		},
		{
			"module_name": "Job Search",
			"type": "module",
			"label": _("Job Search"),
		},
	]
