"""Local contract tests for automation_helpers.py."""

import unittest
from unittest.mock import MagicMock, patch
import requests

import automation_helpers as ah


class TestAutomationContract(unittest.TestCase):
    def test_validate_research_request_normalizes_valid_input(self):
        result = ah.validate_research_request(
            " analyst@example.com ",
            [" Apple ", "Microsoft"],
            " Compare FY2024 revenue ",
            "Urgent",
        )
        self.assertEqual(
            result,
            {
                "recipient": "analyst@example.com",
                "companies": ["Apple", "Microsoft"],
                "question": "Compare FY2024 revenue",
                "priority": "urgent",
            },
        )

    def test_validate_research_request_rejects_invalid_email(self):
        with self.assertRaises(ValueError):
            ah.validate_research_request("not-an-email", ["Apple"], "Revenue?", "normal")

    def test_validate_research_request_rejects_empty_companies(self):
        with self.assertRaises(ValueError):
            ah.validate_research_request("a@b.com", [], "Revenue?", "normal")

    def test_validate_research_request_rejects_empty_question(self):
        with self.assertRaises(ValueError):
            ah.validate_research_request("a@b.com", ["Apple"], "   ", "normal")

    def test_validate_research_request_rejects_invalid_priority(self):
        with self.assertRaises(ValueError):
            ah.validate_research_request("a@b.com", ["Apple"], "Revenue?", "critical")

    def test_extract_research_text_requires_answer_and_evidence(self):
        valid = {"answer": " Revenue grew 5%. ", "documents": [{"id": 1}], "calculations": []}
        self.assertEqual(ah.extract_research_text(valid), "Revenue grew 5%.")

        with self.assertRaises(ValueError):
            ah.extract_research_text({"answer": "   ", "documents": [{"id": 1}], "calculations": []})

        with self.assertRaises(ValueError):
            ah.extract_research_text({"answer": "Revenue grew.", "documents": [], "calculations": []})

    def test_build_webhook_payload_exact_five_keys(self):
        validated = {
            "recipient": "analyst@example.com",
            "companies": ["Apple", "Microsoft"],
            "question": "Compare revenue",
            "priority": "urgent",
        }
        payload = ah.build_webhook_payload(validated, "Verified answer")
        self.assertEqual(
            set(payload.keys()),
            {"recipient", "company", "question", "priority", "report"},
        )
        self.assertEqual(payload["company"], "Apple, Microsoft")

        with self.assertRaises(ValueError):
            ah.build_webhook_payload(validated, "   ")

    @patch("automation_helpers.requests.post")
    def test_post_to_n8n_success(self, mock_post):
        mock_resp = MagicMock(status_code=200, ok=True)
        mock_resp.json.return_value = {
            "status": "success",
            "message": "Urgent research alert submitted.",
            "priority": "urgent",
        }
        mock_post.return_value = mock_resp

        res = ah.post_to_n8n("http://localhost:5678/webhook/atlas-priority", {"a": 1})
        self.assertEqual(res["http_status"], 200)
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["priority"], "urgent")

    @patch("automation_helpers.requests.post")
    def test_post_to_n8n_http_200_with_error_status(self, mock_post):
        mock_resp = MagicMock(status_code=200, ok=True)
        mock_resp.json.return_value = {"status": "error", "message": "Rejected"}
        mock_post.return_value = mock_resp

        res = ah.post_to_n8n("http://localhost:5678/webhook/atlas-priority", {"a": 1})
        self.assertEqual(res["status"], "error")

    @patch("automation_helpers.requests.post")
    def test_post_to_n8n_http_400_and_non_json(self, mock_post):
        mock_resp = MagicMock(status_code=400, ok=False)
        mock_resp.json.side_effect = ValueError("not json")
        mock_post.return_value = mock_resp

        res = ah.post_to_n8n("http://localhost:5678/webhook/atlas-priority", {"a": 1})
        self.assertEqual(res["http_status"], 400)
        self.assertEqual(res["status"], "error")

    @patch("automation_helpers.requests.post")
    def test_post_to_n8n_connection_error(self, mock_post):
        mock_post.side_effect = requests.ConnectionError("Connection refused")
        res = ah.post_to_n8n("http://localhost:5678/webhook/atlas-priority", {"a": 1})
        self.assertEqual(res["http_status"], 0)
        self.assertEqual(res["status"], "error")

    def test_format_automation_status(self):
        self.assertEqual(
            ah.format_automation_status(
                {"http_status": 200, "status": "success", "message": "Urgent alert sent."}
            ),
            "Success: Urgent alert sent.",
        )
        self.assertEqual(
            ah.format_automation_status(
                {"http_status": 400, "status": "error", "message": "Invalid input."}
            ),
            "Error: Invalid input.",
        )

    @patch("automation_helpers.post_to_n8n")
    @patch("automation_helpers.answer_question")
    def test_execute_research_automation_valid_flow(self, mock_answer, mock_post):
        mock_answer.return_value = {
            "answer": "FY2024 revenue comparison.",
            "documents": [{"chunk": "data"}],
            "calculations": [],
        }
        mock_post.return_value = {
            "http_status": 200,
            "status": "success",
            "message": "Normal research email submitted.",
            "priority": "normal",
        }

        msg = ah.execute_research_automation(
            "ws-key",
            "user@example.com",
            ["Apple"],
            "Compare FY2024 revenue",
            "Normal",
            "FAISS",
            True,
            False,
            "http://localhost:5678/webhook/atlas-priority",
        )
        self.assertEqual(msg, "Success: Normal research email submitted.")
        mock_answer.assert_called_once_with(
            "ws-key", "Compare FY2024 revenue", ["Apple"], "Both", "FAISS", True, False
        )

    @patch("automation_helpers.answer_question")
    def test_execute_research_automation_invalid_input_skips_rag(self, mock_answer):
        msg = ah.execute_research_automation(
            "ws-key",
            "bad-email",
            ["Apple"],
            "Compare revenue",
            "normal",
            "FAISS",
            True,
            False,
            "http://localhost:5678/webhook/atlas-priority",
        )
        self.assertTrue(msg.startswith("Error:"))
        mock_answer.assert_not_called()


if __name__ == "__main__":
    unittest.main()