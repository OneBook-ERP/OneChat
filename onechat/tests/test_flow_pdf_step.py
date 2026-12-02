import json
from unittest.mock import patch

import frappe

from onechat.automation import engine, steps
from onechat.tests.compat import UnitTestCase
from onechat.tests.test_flow_engine import edge, node

CONTEXT = {
	"contact": {"name": "C-1", "first_name": "Asha", "mobile_no": "919999999999"},
	"records": {"quote": {"name": "SAL-QTN-0001"}},
	"answers": {},
	"vars": {},
}


def make_run(simulate, **config):
	graph = {
		"nodes": [node("start", "manual_trigger"), node("pdf", "send_record_pdf", **config)],
		"edges": [edge("start", "pdf")],
	}
	return engine.Run(frappe._dict(name="t"), engine.Graph(json.dumps(graph)), CONTEXT, simulate=simulate)


class TestSendRecordPdf(UnitTestCase):
	def test_step_is_registered(self):
		self.assertIn("send_record_pdf", steps.STEPS)

	def test_simulation_describes_instead_of_sending(self):
		run = make_run(True, doctype="Quotation", document="{{records.quote.name}}")
		run.execute(["start"])

		self.assertEqual(run.outbox, [{"from": "system", "text": "Would send Quotation SAL-QTN-0001 as a PDF"}])

	def test_sends_the_print_pdf_as_a_document_with_caption(self):
		run = make_run(False, doctype="Quotation", document="{{records.quote.name}}", text="Hi {{first_name}}, your quotation")
		with patch.object(steps, "build_pdf_file", return_value="/private/files/SAL-QTN-0001.pdf") as build, patch.object(
			engine.Run, "send"
		) as send:
			steps.send_record_pdf(run, "pdf", {"doctype": "Quotation", "document": "{{records.quote.name}}",
				"print_format": "Quotation Letter", "text": "Hi {{first_name}}, your quotation"})

		build.assert_called_once_with("Quotation", "SAL-QTN-0001", "Quotation Letter")
		send.assert_called_once_with(
			content_type="document", message="Hi Asha, your quotation", attach="/private/files/SAL-QTN-0001.pdf"
		)

	def test_only_customer_documents_can_be_sent(self):
		run = make_run(False, doctype="User", document="Administrator")
		with self.assertRaises(frappe.ValidationError):
			steps.send_record_pdf(run, "pdf", {"doctype": "User", "document": "Administrator"})

	def test_document_is_required(self):
		run = make_run(False, doctype="Quotation", document="{{records.missing.name}}")
		with self.assertRaises(frappe.ValidationError):
			steps.send_record_pdf(run, "pdf", {"doctype": "Quotation", "document": "{{records.missing.name}}"})
