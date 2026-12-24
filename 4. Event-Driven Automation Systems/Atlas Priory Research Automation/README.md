# Atlas Priority Research Automation

## 1. Project Goal
Extend **Atlas — Company Research Assistant** (Gradio + RAG backend) with an event-driven research request and priority escalation workflow powered by **n8n**. Employees select uploaded company files, enter a custom research question, choose a `normal` or `urgent` priority, generate a grounded answer through Atlas, and route formatted HTML emails through n8n with explicit success and error feedback.

## 2. Architecture Summary
```text
Gradio UI (app_automation.py)
  -> Python Validation & Orchestration (automation_helpers.py)
  -> Existing Atlas RAG Backend (backend.py :: answer_question(..., source="Both"))
  -> HTTP POST JSON (5-field contract) -> Local n8n Webhook (/webhook/atlas-priority)
  -> If (Validate Request) --[False]--> Respond to Webhook (HTTP 400)
        | [True]
        v
  Basic LLM Chain (DeepSeek Chat Model) --[Error]--> Respond to Webhook (HTTP 502)
        | [Success]
        v
  Markdown (Markdown to HTML)
        |
        v
  If (Is Urgent?)
    |-- [True]  -> Send Urgent Research Email  --[Success]-> HTTP 200 (urgent)
    |                                          --[Error]  -> HTTP 502
    +-- [False] -> Send Normal Research Email  --[Success]-> HTTP 200 (normal)
                                               --[Error]  -> HTTP 502
```

## 3. Local Setup (Python & n8n)

### Prerequisites
- Python 3.11 or 3.12
- Node.js + local n8n (`npm install -g n8n`)
- DeepSeek API key and an SMTP account configured inside n8n

### Python Setup
**Windows (PowerShell):**
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# Add your DEEPSEEK_API_KEY in .env
.\.venv\Scripts\python.exe app_automation.py
```

**macOS / Linux:**
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
# Add your DEEPSEEK_API_KEY in .env
.venv/bin/python app_automation.py
```

Atlas runs locally at `http://127.0.0.1:7860`.

### n8n Setup
```powershell
n8n start
```
Open `http://localhost:5678`, import the workflow below, attach your credentials, and publish/activate it.

## 4. Environment Variables (`.env.example`)
```text
DEEPSEEK_API_KEY=your_deepseek_api_key_here
N8N_WEBHOOK_URL=http://localhost:5678/webhook/atlas-priority
```
Never commit `.env`, API keys, or SMTP credentials.

## 5. Importing the n8n Workflow
1. Open local n8n at `http://localhost:5678` and create a new workflow.
2. Open the top-right menu (**...**) -> **Import from File...** and select `n8n_workflow/atlas_priority_workflow.json`.
3. Attach your local **DeepSeek Chat Model** credential to the **DeepSeek Chat Model** node.
4. Attach your **SMTP** credential and sender email to both **Send Urgent Research Email** and **Send Normal Research Email**.
5. Save and **Publish / Activate** the workflow so `http://localhost:5678/webhook/atlas-priority` is live.

## 6. Test Commands

### Automated Contract Unit Tests (Mocked — No Live n8n/LLM Required)
**Windows (PowerShell):**
```powershell
.\.venv\Scripts\python.exe -m unittest -v test_automation_contract.py
```
**macOS / Linux:**
```bash
.venv/bin/python -m unittest -v test_automation_contract.py
```

### Direct Webhook Validation Test (T4)
```powershell
.\.venv\Scripts\python.exe -c "import requests; r = requests.post('http://localhost:5678/webhook/atlas-priority', json={'recipient': 'test@example.com', 'company': 'Apple', 'question': 'Test', 'priority': 'high', 'report': 'Sample report'}, timeout=30); print(r.status_code, r.text)"
```

## 7. Test Results

### Unit Tests
- **Command:** `.\.venv\Scripts\python.exe -m unittest -v test_automation_contract.py`
- **Result:** **14 / 14 passed** (`0` failures, `0.005s`)

### End-to-End Manual Test Matrix (T1-T6)
| ID | Scenario | Expected | Actual Result | Status |
|---|---|---|---|---|
| T1 | Valid `normal` request via Atlas UI | Normal email + HTTP 200 | UI showed `Success: Normal research email submitted.`; inbox received `Atlas Research \| Apple` with FY2024 revenue (`$391,035 million`). | Pass |
| T2 | Valid `urgent` request via Atlas UI | Urgent email + HTTP 200 | UI showed `Success: Urgent research alert submitted.`; inbox received `URGENT \| Atlas Research \| Apple` with FY2024 revenue (`$391,035 million`). | Pass |
| T3 | Invalid email in Atlas UI | UI validation error, no webhook call | UI showed `Error: Enter a valid recipient email address.`; n8n was not triggered. | Pass |
| T4 | Invalid priority (`high`) sent directly to n8n | HTTP 400; no LLM/email run | Returned `400 {"status":"error","message":"Invalid recipient, company, question, priority, or report."}`; stopped at validation `If` node. | Pass |
| T5 | Empty question in Atlas UI | UI validation error before RAG | UI showed `Error: Enter a custom research question.` before RAG or webhook call. | Pass |
| T6 | n8n stopped during valid request | Connection error, not success | UI showed `Error: Could not connect to the n8n webhook.` cleanly without crashing Gradio. | Pass |

Sanitized evidence screenshots are saved in `screenshots/`.

## 8. What Changed from Lesson 3
- Added `app_automation.py` and `automation_helpers.py` while leaving `backend.py` and `app_n8n.py` unchanged.
- Added **Section 4: Smart Research Request & Priority Escalation** with a custom research question input, `normal`/`urgent` priority dropdown, **Send Research Request** button, and read-only **Automation Status** output.
- Replaced the fixed research question with user-entered questions passed to `answer_question(..., source="Both", ...)`.
- Built a separate `/webhook/atlas-priority` n8n workflow with webhook-side validation (`400`), conditional priority routing (`Is Urgent?`), distinct Normal/Urgent email subjects, and explicit `200`/`400`/`502` JSON responses.
- Added contract unit tests (`test_automation_contract.py`) covering validation, evidence checks, payload shape, HTTP error handling, and orchestration.

## 9. Limitations
- **Local-only unauthenticated webhook:** Authentication is set to `None` only for local coursework; deployed systems require webhook authentication, HTTPS, and access controls.
- **Basic email format check:** Validation checks syntax only and does not verify whether a domain or inbox exists.
- **SMTP handoff vs. delivery:** A `200` / `success` reply confirms SMTP acceptance only and does not guarantee final inbox delivery or prevent bounces.
- **Evidence verification:** Non-empty `documents` or `calculations` confirms retrieved evidence exists, but users should still verify reported figures against source files.


