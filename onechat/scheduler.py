import frappe

from onechat.automation import engine
from onechat.campaigns import ab_test
from onechat.inbox import followups, service
from onechat.workspace import shifts

EVERY_MINUTE = (
	engine.tick,
	followups.run,
	shifts.run,
	ab_test.run,
	service.run,
)


def every_minute():
	for task in EVERY_MINUTE:
		run_task(task)


def run_task(task):
	try:
		task()
		frappe.db.commit()  # nosemgrep: frappe-manual-commit - keep each finished task when a later one fails
	except Exception:
		frappe.db.rollback()
		frappe.log_error(title=f"OneChat scheduled task {task.__module__}.{task.__name__}")
