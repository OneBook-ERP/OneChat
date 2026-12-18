from unittest.mock import patch

import frappe

from onechat import hooks, scheduler
from onechat.automation import engine
from onechat.campaigns import ab_test
from onechat.inbox import followups, service
from onechat.tests.compat import UnitTestCase
from onechat.workspace import shifts


class TestEveryMinute(UnitTestCase):
	def test_one_job_runs_all_minute_tasks(self):
		self.assertEqual(hooks.scheduler_events["cron"]["* * * * *"], ["onechat.scheduler.every_minute"])
		self.assertEqual(
			scheduler.EVERY_MINUTE,
			(engine.tick, followups.run, shifts.run, ab_test.run, service.run),
		)

	def test_a_failing_task_is_logged_and_the_others_still_run(self):
		ran = []

		def first():
			ran.append("first")

		def broken():
			raise ValueError("boom")

		def last():
			ran.append("last")

		with (
			patch.object(scheduler, "EVERY_MINUTE", (first, broken, last)),
			patch.object(frappe.db, "commit") as commit,
			patch.object(frappe.db, "rollback") as rollback,
			patch.object(frappe, "log_error") as log_error,
		):
			scheduler.every_minute()

		self.assertEqual(ran, ["first", "last"])
		self.assertEqual(commit.call_count, 2)
		rollback.assert_called_once_with()
		self.assertTrue(log_error.call_args.kwargs["title"].endswith(".broken"))
