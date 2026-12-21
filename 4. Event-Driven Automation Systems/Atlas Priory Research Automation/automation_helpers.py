"""Helper functions for the Atlas priority research automation workflow."""

import re
import requests
from backend import answer_question

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
VALID_PRIORITIES = {"normal", "urgent"}


def validate_research_request(
    recipient: str,
    companies: list[str],
    question: str,
    priority: str,
) -> dict:
    """Return normalized input fields or raise ValueError."""
    clean_recipient = (recipient or "").strip() if isinstance(recipient, str) else ""
    if not clean_recipient or not EMAIL_PATTERN.match(clean_recipient):
        raise ValueError("Enter a valid recipient email address.")

    if isinstance(companies, str):
        raw_companies = [companies]
    elif isinstance(companies, (list, tuple, set)):
        raw_companies = list(companies)
    else:
        raw_companies = []

    clean_companies = [
        str(c).strip() for c in raw_companies if c is not None and str(c).strip()
    ]
    if not clean_companies:
        raise ValueError("Select at least one company.")

    clean_question = (question or "").strip() if isinstance(question, str) else ""
    if not clean_question:
        raise ValueError("Enter a custom research question.")

    clean_priority = (priority or "").strip().lower() if isinstance(priority, str) else ""
    if clean_priority not in VALID_PRIORITIES:
        raise ValueError("Priority must be 'normal' or 'urgent'.")

    return {
        "recipient": clean_recipient,
        "companies": clean_companies,
        "question": clean_question,
        "priority": clean_priority,
    }


def extract_research_text(research_result: dict) -> str:
    """Return a non-empty Atlas answer supported by at least one evidence item."""
    if not isinstance(research_result, dict):
        raise ValueError("Atlas returned an invalid research result.")

    answer = research_result.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Atlas returned an empty research answer.")

    documents = research_result.get("documents") or []
    calculations = research_result.get("calculations") or []
    if not documents and not calculations:
        raise ValueError("Atlas returned no supporting document or table evidence.")

    return answer.strip()


def build_webhook_payload(validated: dict, report: str) -> dict:
    """Return recipient, company, question, priority and report for n8n."""
    if not isinstance(report, str) or not report.strip():
        raise ValueError("Research report cannot be empty.")

    if not isinstance(validated, dict):
        raise ValueError("Validated request data is missing.")

    companies = validated.get("companies") or []
    clean_companies = [str(c).strip() for c in companies if str(c).strip()]
    if not clean_companies:
        raise ValueError("At least one company is required in the payload.")

    return {
        "recipient": str(validated["recipient"]).strip(),
        "company": ", ".join(clean_companies),
        "question": str(validated["question"]).strip(),
        "priority": str(validated["priority"]).strip().lower(),
        "report": report.strip(),
    }


def post_to_n8n(
    webhook_url: str,
    payload: dict,
    timeout: int = 180,
) -> dict:
    """POST JSON and return a normalized HTTP/workflow result dict."""
    if not webhook_url or not isinstance(webhook_url, str) or not webhook_url.strip():
        return {
            "http_status": 0,
            "status": "error",
            "message": "Webhook URL is not configured.",
        }

    try:
        response = requests.post(webhook_url.strip(), json=payload, timeout=timeout)
    except requests.exceptions.Timeout:
        return {
            "http_status": 0,
            "status": "error",
            "message": f"n8n did not respond within {timeout} seconds.",
        }
    except requests.RequestException:
        return {
            "http_status": 0,
            "status": "error",
            "message": "Could not connect to the n8n webhook.",
        }

    http_status = response.status_code

    try:
        data = response.json()
    except ValueError:
        return {
            "http_status": http_status,
            "status": "error",
            "message": "n8n returned a non-JSON response.",
        }

    if not isinstance(data, dict):
        return {
            "http_status": http_status,
            "status": "error",
            "message": "n8n returned an unexpected response format.",
        }

    workflow_status = str(data.get("status", "")).strip().lower()
    is_success = response.ok and workflow_status == "success"
    message = str(data.get("message", "")).strip()

    if not message:
        message = (
            "Workflow completed successfully."
            if is_success
            else f"Workflow failed with HTTP {http_status}."
        )

    result = {
        "http_status": http_status,
        "status": "success" if is_success else "error",
        "message": message,
    }
    if data.get("priority"):
        result["priority"] = str(data["priority"]).strip().lower()

    return result


def format_automation_status(result: dict) -> str:
    """Return a safe user-facing Success: or Error: message."""
    if not isinstance(result, dict):
        return "Error: Invalid workflow response."

    http_status = result.get("http_status", 0)
    status = str(result.get("status", "")).strip().lower()
    message = str(result.get("message", "")).strip()

    if isinstance(http_status, int) and 200 <= http_status < 300 and status == "success":
        return f"Success: {message or 'Research request processed.'}"

    return f"Error: {message or 'Automation request failed.'}"


def execute_research_automation(
    key,
    recipient: str,
    companies: list[str],
    question: str,
    priority: str,
    store_type: str,
    rerank: bool,
    hybrid: bool,
    webhook_url: str,
) -> str:
    """Validate -> Atlas answer_question -> payload -> webhook -> UI status."""
    try:
        validated = validate_research_request(recipient, companies, question, priority)
    except ValueError as exc:
        return f"Error: {exc}"

    try:
        research_result = answer_question(
            key,
            validated["question"],
            validated["companies"],
            "Both",
            store_type,
            rerank,
            hybrid,
        )
        report = extract_research_text(research_result)
        payload = build_webhook_payload(validated, report)
    except ValueError as exc:
        return f"Error: {exc}"
    except Exception:
        return "Error: Atlas could not generate the research answer."

    result = post_to_n8n(webhook_url, payload)
    return format_automation_status(result)